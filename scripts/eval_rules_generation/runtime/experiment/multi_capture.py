"""Run prepared multi-case sampling on a byte-preserved experiment subject.

Program/API-only runtime. This entry reads subject HTML only in the browser;
it never asks Codex to locate objects, inspect functionality, or supply verdicts.
"""
from __future__ import annotations
import argparse
import copy
import json
import shutil
from pathlib import Path
from datetime import datetime,timezone

from ...preparation.compiler import digest
from ...preparation.policy import POLICY_PATH,read_json,preflight
from ...preparation.multi_case.storage import save_json
from ...preparation.multi_case import driver
from ...preparation.multi_case.compat import isolated
from ...preparation.multi_case.coverage import audit_steps
from ...preparation.evidence_packet import link_conditions,validate_packet,validate_resolution
from .multi_resolver import make_config,resolve,resolve_inventory
from .stable_capture import StableRecorder,wait_fonts

def guarded_locator(rec,step):
    target=rec.certificate['targets'][step['target']]
    if target['status']!='RESOLVED':raise ValueError('EVAL-ASSIGN-FAIL: action target unresolved: '+step['target'])
    return driver.locator(rec,step)

_point=isolated(driver.point,locator=guarded_locator)
_base_act=isolated(driver.act,locator=guarded_locator,point=_point)
def _act(rec,step):
    if step.get('action') in {'wheel','scrollbar_drag'} and step.get('target'):
        guarded_locator(rec,step)
    if step.get('action')=='wait' and 'since_navigation_ms' in step:
        desired=step['since_navigation_ms'];before=rec.page.evaluate('performance.now()')
        rec.page.wait_for_timeout(max(0,desired-before));actual=rec.page.evaluate('performance.now()')
        rec.action('wait',declaration=step,actual_navigation_ms=actual,lateness_ms=max(0,actual-desired))
        return
    return _base_act(rec,step)
_run_scenario=isolated(driver.run_scenario,act=_act)

def certificate_from_assignments(inventory,registry,subject,assignments):
    """Validate an API's logical target→candidate IDs against actual inventory.

    An API may report uncertainty, never invent selectors. Empty/duplicate/extra
    target IDs are rejected. The complete selection and identity reason remain.
    """
    if set(assignments)!=set(registry['targets']):raise ValueError('API target coverage mismatch')
    byid={c['candidate_id']:c for c in inventory['candidates']};targets={}
    for key,value in assignments.items():
        ids=value.get('candidate_ids',[])
        if len(ids)!=len(set(ids)) or not set(ids)<=byid.keys():raise ValueError('invalid API candidate IDs: '+key)
        certain=value.get('status')=='RESOLVED' and bool(ids) and value.get('scope_complete') is True
        members=[{k:byid[i][k] for k in ('candidate_id','selector','kind','text_node_index') if k in byid[i]} for i in ids]
        members.sort(key=lambda m:byid[m['candidate_id']]['document_order'])
        targets[key]={'status':'RESOLVED' if certain else 'UNRESOLVED','scope_complete':certain,'members':members,
                      'reason':value.get('reason'),'absence_certified':False,'method':'API_IDENTITY_WITH_PROGRAM_VALIDATION'}
    return {'contract_version':'resolved-probes/1.0','case_id':registry['case_id'],'subject_sha256':subject['output_sha256'],
            'method':'API_IDENTITY_WITH_PROGRAM_VALIDATION','actor':'api_validated_by_program','candidate_ids':list(byid),'targets':targets,'inventory':inventory,'formal_final_score':None}

def collect(case:Path,subject_path:Path,out:Path,model_id:str,*,config_path:Path|None=None,
            certificate_path:Path|None=None,scenarios:list[str]|None=None,prepare_only:bool=False,subject_kind:str='model_output',
            judge_config:dict|Path|None=None,api_resolve:bool=True,plan_override:Path|None=None,
            browser_args:list[str]|None=None):
    from playwright.sync_api import sync_playwright
    case,subject_path,out=case.resolve(),subject_path.resolve(),out.resolve()
    directory=case/'evaluation_preparation/v1'
    plan_path=Path(plan_override).resolve() if plan_override else directory/'acquisition_plan.json'
    plan=read_json(plan_path);registry=read_json(directory/'target_registry.json');reference=read_json(directory/'gt_reference.json')
    if plan['sources']['input_sha256']!=digest(case/'input.json'):raise ValueError('prepared plan input changed')
    manual=(case/read_json(directory/'evaluation_config.json')['manual_rules_path']).resolve()
    if not manual.is_relative_to(case):raise ValueError('manual source escapes case directory')
    if plan['sources']['manual_sha256']!=digest(manual):raise ValueError('prepared plan manual changed')
    if out.exists():raise ValueError('use a new run directory; prior evidence is immutable')
    out.mkdir(parents=True)
    original=out/'original.html';shutil.copyfile(subject_path,original)
    if subject_kind not in {'model_output','gt_diagnostic','synthetic_fixture'}:raise ValueError('unsupported subject kind')
    subject={'case_id':plan['case_id'],'subject_kind':subject_kind,'model_id':model_id,
             'output_sha256':digest(original),'input_sha256':digest(case/'input.json')}
    save_json(out/'subject_manifest.json',subject)
    run={'contract_version':'experiment-multi-capture/1.0','case_id':case.name,'model_id':model_id,
         'status':'RUNNING','started_at':datetime.now(timezone.utc).isoformat(),'source_path':str(subject_path),
         'plan_sha256':digest(plan_path),'plan_path':str(plan_path),'formal_final_score':None,
         'browser_args':list(browser_args or []),'ignored_default_browser_args':['--hide-scrollbars']}
    if plan_override:shutil.copyfile(plan_path,out/'acquisition_plan.json')
    save_json(out/'run_manifest.json',run)
    policy=read_json(POLICY_PATH);baseline=policy['environment'];environment=preflight(policy,read_json(directory/'evaluation_config.json'))
    config=read_json(config_path) if config_path else make_config(registry,reference)
    save_json(out/'target_config.json',config)
    samples=[];assets=[];outcomes=[];selected=scenarios or list(plan['scenarios'])
    if not set(selected)<=plan['scenarios'].keys():raise ValueError('unknown scenario')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=baseline['browser_channel'],headless=True,ignore_default_args=['--hide-scrollbars'],args=browser_args or [])
        context=browser.new_context(viewport=baseline['viewport'],device_scale_factor=baseline['device_scale_factor'],locale=baseline['locale'],timezone_id=baseline['timezone_id'],reduced_motion=baseline['reduced_motion'],java_script_enabled=False)
        # A benchmark output is one inline file. Keep resource access inside
        # that subject, including local file URLs as well as remote requests.
        subject_url=original.as_uri()
        context.route('**/*',lambda route:route.continue_() if route.request.url.split('#',1)[0].split('?',1)[0]==subject_url or route.request.url.startswith(('data:','about:')) else route.abort())
        try:
            page=context.new_page();page.goto(original.as_uri());wait_fonts(page)
            certificate=read_json(certificate_path) if certificate_path else resolve(page,registry,reference,subject,config)
            if api_resolve and subject_kind=='model_output' and not certificate_path:
                from .identity_audit import audit
                from ..common import error_record
                effective_judge=judge_config if isinstance(judge_config,dict) else read_json(judge_config or Path(__file__).with_name('judge_config.json'))
                # Actual cases exposed confident but wrong broad-parent/group
                # proposals. Audit all identities, not merely unresolved rows.
                save_json(out/'target_bindings_proposal.json',certificate)
                save_json(out/'target_bindings.json',certificate)
                try:
                    certificate=read_json(audit(case,out,out/'identity_audit',effective_judge))
                except Exception as exc:
                    save_json(out/'identity_audit_failure.json',{'status':'UNRESOLVED','error':error_record(exc,local=isinstance(exc,ValueError)),
                        'boundary':'Unaudited proposals are not promoted to resolved identities after an API failure.'})
                    for target in certificate['targets'].values():
                        target.update(status='UNRESOLVED',scope_complete=False,proposed_members=target['members'],members=[],
                                      reason='Complete semantic identity audit failed; heuristic proposal retained separately, not used as a scoring target.')
            validate_resolution(plan,certificate,subject,formal=subject_kind=='model_output')
            save_json(out/'target_bindings.json',certificate)
            page.screenshot(path=str(out/'initial.png'),full_page=True,animations='allow')
            page.close()
            if not prepare_only:
                for name in selected:
                    page=context.new_page();page.goto(original.as_uri());wait_fonts(page)
                    recorder=StableRecorder(page,plan,certificate,out);recorder.samples,recorder.assets=samples,assets
                    try:outcomes.append(_run_scenario(recorder,name))
                    except Exception as exc:outcomes.append({'scenario':name,'restore':'UNRESOLVED','acquisition_error':str(exc)})
                    finally:
                        page.close()
                        save_json(out/'progress.json',{'completed_scenarios':len(outcomes),'total_scenarios':len(selected),'samples':len(samples),'assets':len(assets),'last':outcomes[-1]})
        finally:context.close();browser.close()
    conditions=link_conditions(plan,samples,certificate)
    complete=all(c['capture_status']=='CAPTURED' for c in conditions) and all(o['restore']=='PASS' for o in outcomes)
    limits=copy.deepcopy(plan['sampling'].get('sampling_gaps',[]))
    indexed_scenarios={name for name,s in plan['scenarios'].items() if any('member_index' in step for step in s.get('steps',[]))}
    affected=[c['evidence_id'] for c in plan['conditions'] if any(plan['state_templates'][state]['scenario'] in indexed_scenarios for state in c['required_states'])]
    if affected and subject_kind=='model_output':
        limits.append({'affected_evidence':affected,'reason':'Prepared member-index paths operate on the actual DOM-ordered target inventory. Identity matching does not independently certify board-coordinate, disk-rank or legal-game-path equivalence across implementations. Judge must verify actual hit targets and path applicability before treating a failed path as model failure; ambiguous path transfer is UNRESOLVED.'})
    packet={'contract_version':'independent-evidence-packet/1.0','case_id':plan['case_id'],'subject':subject,
            'input_fields':read_json(case/'input.json'),'plan_sha256':run['plan_sha256'],'plan_sources':plan['sources'],
            'resolution':certificate,'environment_check':environment,'samples':samples,'assets':assets,'conditions':conditions,
            'scenario_outcomes':outcomes,'collector_status':'CAPTURE_COMPLETED' if complete else 'INCOMPLETE',
            'measurement_boundary':'Program-captured facts only; missing identity/state is evaluator UNRESOLVED, not model FAIL',
            'known_sampling_limits':limits,'formal_final_score':None}
    audit_steps(plan,packet);validate_packet(packet,out)
    if digest(subject_path)!=subject['output_sha256'] or digest(plan_path)!=run['plan_sha256']:raise ValueError('source changed during capture')
    save_json(out/'evidence_packet.json',packet)
    summary={'status':packet['collector_status'],'case_id':case.name,'model_id':model_id,'counts':{
        'targets':len(certificate['targets']),'resolved_targets':sum(t['status']=='RESOLVED' for t in certificate['targets'].values()),
        'samples':len(samples),'assets':len(assets),'conditions':len(conditions),'captured_conditions':sum(c['capture_status']=='CAPTURED' for c in conditions)},
        'incomplete':[{'evidence_id':c['evidence_id'],'gaps':c['capture_gaps']} for c in conditions if c['capture_status']!='CAPTURED'],
        'scenario_outcomes':outcomes,'API_called':any(out.glob('identity_*/attempt-*.json')),'formal_final_score':None}
    save_json(out/'acquisition_check.json',summary)
    run.update(status='COMPLETED',completed_at=datetime.now(timezone.utc).isoformat(),result=summary)
    save_json(out/'run_manifest.json',run)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('case','subject','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--model',required=True);p.add_argument('--config',type=Path);p.add_argument('--certificate',type=Path)
    p.add_argument('--subject-kind',choices=['model_output','gt_diagnostic','synthetic_fixture'],default='model_output')
    p.add_argument('--judge-config',type=Path);p.add_argument('--no-api-resolve',action='store_true')
    p.add_argument('--plan',type=Path)
    p.add_argument('--scenario',action='append');p.add_argument('--prepare-only',action='store_true')
    a=p.parse_args();print(json.dumps(collect(a.case,a.subject,a.out,a.model,config_path=a.config,certificate_path=a.certificate,scenarios=a.scenario,prepare_only=a.prepare_only,subject_kind=a.subject_kind,judge_config=a.judge_config,api_resolve=not a.no_api_resolve,plan_override=a.plan),ensure_ascii=False))

if __name__=='__main__':main()
