"""Immutable-run scoring CLI. Formal subjects are handled by programs/API only."""
from __future__ import annotations
import argparse
import copy
import json
from datetime import datetime
from pathlib import Path
from .common import ROOT,read,write,sha,new_directory,now,error_record,fingerprint,validate_contract,apply_condition_transform
from . import release as releases
from .evidence_collector import browser_context,collect
from .target_resolver import resolve
from .deterministic_evaluator import evaluate as evaluate_facts
from .quality_gates import evaluate as evaluate_gates
from .api_judge import judge,apply_judge,BudgetedClient
from .causal_bindings import bind as bind_dependencies
from .dependency_branches import adapt as adapt_branches
from ..preparation.policy import POLICY_PATH,preflight
from ..preparation.browser_policy import install_resource_observer

def subject_identity(release,case,manifest_path=None,fixture_path=None,existing_output=None,model_id=None):
    if existing_output is not None:
        if manifest_path or fixture_path or not model_id:
            raise ValueError('existing-output experiment requires one output and a model label')
        path=Path(existing_output).resolve()
        if not path.is_file():raise ValueError('experiment output file missing')
        return {'case_id':release['case_id'],'subject_kind':'model_output','experiment_mode':'DEC-030',
                'model_id':model_id,'output_path':str(path),'output_sha256':sha(path),
                'evaluation_input_sha256':sha(case/'input.json'),'input_sha256':sha(case/'input.json'),
                'evaluation_bundle_id':release['bundle_id'],'authorization':'DEC-030',
                'provenance_boundary':'Current file evaluated against current rules; no generation timestamp or generation-input claim is made.'},path
    if manifest_path:
        manifest=read(manifest_path)
        validate_contract('subject_manifest',manifest)
        required=('case_id','subject_kind','output_path','output_sha256','input_sha256','model_id',
                  'generation_prompt_sha256','generated_at','generation_prompt_path')
        if any(not manifest.get(k) for k in required):raise ValueError('subject manifest missing provenance')
        if manifest['subject_kind']!='model_output' or manifest['case_id']!=release['case_id']:
            raise ValueError('subject identity mismatch')
        if 'generation_provenance' in manifest:
            from .provenance import validate_existing
            path=validate_existing(release,case,manifest)
        else:
            if manifest['rules_bundle_id']!=release['bundle_id']:
                raise ValueError('subject was not generated for the selected frozen rules')
            if datetime.fromisoformat(manifest['generated_at'])<datetime.fromisoformat(release['frozen_at']):
                raise ValueError('subject predates rules freeze')
            path=Path(manifest['output_path']).resolve()
        if sha(Path(manifest['generation_prompt_path']))!=manifest['generation_prompt_sha256']:
            raise ValueError('generation prompt identity mismatch')
    else:
        path=Path(fixture_path).resolve() if fixture_path else case/'ground_truth.html'
        if fixture_path and not path.is_relative_to((case/'evaluation_runtime/fixtures').resolve()):
            raise ValueError('synthetic fixtures must stay in the case fixture directory')
        manifest={'case_id':release['case_id'],'subject_kind':'gt_diagnostic','input_sha256':sha(case/'input.json'),
                  'output_sha256':sha(path),'output_path':str(path),'diagnostic_source':'synthetic_fixture' if fixture_path else 'ground_truth'}
    if manifest['input_sha256']!=sha(case/'input.json') or sha(path)!=manifest['output_sha256']:
        raise ValueError('input/output source identity mismatch')
    return manifest,path

def missing_rows(compiled,reason):
    return [{'evidence_id':r['id']+'.'+c['id'],'requirement_id':r['id'],'condition_id':c['id'],
             'mandatory':c.get('mandatory',True),'verdict':'UNRESOLVED','reason':reason,'atoms':[],
             'unresolved_atoms':['EVAL-STAGE-UNAVAILABLE'],'evidence_refs':[]}
            for r in compiled['requirements'] for c in r['conditions']]

def run(release_path,out,subject_manifest=None,fixture=None,api_diagnostic=False,max_judge_evidence=None,existing_output=None,model_id=None,*,cost_client_factory=None):
    from playwright.sync_api import sync_playwright
    from .aggregate_scores import aggregate
    out=new_directory(out)
    manifest={'contract_version':'evaluation-run/1.0','started_at':now(),'state':'STARTING','stages':[],
              'release_path':str(Path(release_path).resolve()),'formal_score':None}
    write(out/'run_manifest.json',manifest)
    stage='release_preflight';compiled=None;gates=[];rows=[];environment={};subject={};release={};cost_client=None
    def record(name,status,**details):
        if cost_client is not None:
            cost_client.stage=name
        manifest['stages'].append({'stage':name,'status':status,'at':now(),**details})
        write(out/'run_manifest.json',manifest)
    try:
        release=releases.validate(release_path)
        case=ROOT/release['paths']['case'];preparation=ROOT/release['paths']['preparation'];runtime=ROOT/release['paths']['runtime']
        compiled=read(preparation/'compiled_eval_rules.json');plan=read(preparation/'acquisition_plan.json')
        policy=read(ROOT/release['policy_ref']['path'] if release.get('policy_ref') else POLICY_PATH);config=read(runtime/'runtime_config.json')
        initial_judge_config=read(runtime/'judge_config.json')
        judge_protocol=initial_judge_config.get('judge_protocol',initial_judge_config.get('transport_protocol'))
        if judge_protocol in ('light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'):
            from .light_batching import effective_config
            initial_judge_config=effective_config(initial_judge_config)
        if judge_protocol in ('compact-batched-judge/1.0','light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2') and (initial_judge_config.get('enabled') or api_diagnostic):
            from .cost_control import CostClient
            budget_config=({**initial_judge_config,'enabled':True,'status':'DIAGNOSTIC_OVERRIDE_NOT_FORMAL'}
                           if api_diagnostic else initial_judge_config)
            cost_client=(cost_client_factory(budget_config,out/'api_budget.json') if cost_client_factory else CostClient(budget_config,out/'api_budget.json'))
        subject,path=subject_identity(release,case,subject_manifest,fixture,existing_output,model_id)
        if cost_client is not None:cost_client.subject_id=subject.get('model_id','GT')
        manifest.update(bundle_id=release['bundle_id'],subject=subject,release_sha256=sha(release_path))
        if api_diagnostic and subject['subject_kind']!='gt_diagnostic':raise ValueError('diagnostic API override forbidden for model subjects')
        write(out/'subject_manifest.json',subject)
        # Byte-for-byte snapshot, never repaired or normalized.
        original=out/'original.html';original.write_bytes(path.read_bytes())
        if sha(original)!=subject['output_sha256']:raise ValueError('subject changed while snapshotting')
        record(stage,'PASS')
        stage='environment_preflight'
        environment=preflight(policy,read(preparation/'evaluation_config.json'))
        write(out/'environment_check.json',environment)
        record(stage,environment['status'])
        if environment['status']!='PASS':raise RuntimeError('environment mismatch')
        stage='quality_gate'
        html=original.read_text(encoding='utf8')
        browser_facts={'navigation_ok':False,'failure_origin':'evaluator'}
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel=policy['environment']['browser_channel'],headless=True)
            try:
                context=browser_context(browser,policy);page=context.new_page();network=[]
                install_resource_observer(context,original,policy,network)
                try:
                    page.goto(original.resolve().as_uri(),wait_until='load')
                    browser_facts.update(page.evaluate("()=>({dom_complete:!!document.documentElement&&!!document.body&&document.readyState==='complete'})"))
                    browser_facts.update(navigation_ok=True,evaluable_content=bool(html.strip()),
                                         failure_origin='model' if not html.strip() else None,
                                         observed_resource_urls=[r['url'] for r in network],resource_requests=network,evidence_refs=['browser:preflight'])
                    if any(r.get('predicate')=='forbid_rendered_media' for r in config.get('gate_runtime',{}).get('forbidden_rules',[])):
                        # Census only when an input.forbidden entry declares it; JS-built media need a settled page.
                        from .quality_gates import MEDIA_CENSUS_JS
                        page.evaluate('async()=>{await document.fonts.ready;}');page.wait_for_timeout(500)
                        browser_facts['rendered_media']=page.evaluate(MEDIA_CENSUS_JS)
                except Exception as exc:
                    browser_facts['error']=error_record(exc)
                write(out/'gate_browser_facts.json',browser_facts)
                gate_policy={**policy,**config,'gate_runtime':{**policy.get('gate_runtime',{}),**config.get('gate_runtime',{}),
                             'declared_gate_ids':[g['id'] for g in compiled.get('quality_gate',[])]}}
                gates=evaluate_gates(html,gate_policy,read(case/'input.json'),browser_facts)
                write(out/'gate_results.json',gates)
                fatal=any(g['fatal'] and g['verdict']=='FAIL' for g in gates)
                g1=next(g for g in gates if g['gate_id']=='G1')
                record(stage,'FATAL' if fatal else g1['verdict'])
                if fatal or g1['verdict']=='UNRESOLVED':
                    context.close();rows=missing_rows(compiled,'fatal gate' if fatal else 'G1 evaluator preflight unresolved')
                else:
                    stage='target_assignment'
                    if cost_client is not None:cost_client.stage=stage
                    page.evaluate('async()=>{await document.fonts.ready;}')
                    # Prime platform font fallback before taking candidate geometry.
                    # No page styles, viewport or source HTML are changed.
                    page.screenshot(scale='css',animations='allow')
                    page.evaluate('async()=>{await document.fonts.ready;}')
                    resolver_config=read(runtime/'resolver_config.json')
                    identity_config=read(runtime/'judge_config.json')
                    if judge_protocol=='light-judge/1.2.2':
                        resolver_config={**resolver_config,'binding_validation':'binding-types/1.2.2-r2'}
                        identity_config={**identity_config,'binding_validation':'binding-types/1.2.2-r2',
                                         'identity_resolver_config':resolver_config}
                    if config.get('gt_reference_diagnostic') is True and subject['subject_kind']=='gt_diagnostic' and not fixture:
                        from ..preparation.acquisition_rehearsal import gt_certificate
                        certificate=gt_certificate(read(preparation/'target_registry.json'),read(preparation/'gt_reference.json'),subject['output_sha256'])
                    else:
                        certificate=resolve(page,read(preparation/'target_registry.json'),read(preparation/'gt_reference.json'),subject,resolver_config)
                    from .target_resolver import enforce_identity_declarations
                    certificate=enforce_identity_declarations(certificate,resolver_config)
                    if (subject.get('experiment_mode')=='DEC-030' or config.get('enable_api_identity_fallback') is True) and any(t['status']!='RESOLVED' for t in certificate['targets'].values()):
                        from .experiment.resolve_api import fallback
                        certificate=fallback(page,certificate,read(preparation/'target_registry.json'),identity_config,out/'identity_api',call=cost_client)
                    write(out/'target_bindings.json',certificate)
                    record(stage,'PASS' if all(t['status']=='RESOLVED' for t in certificate['targets'].values()) else 'UNRESOLVED')
                    context.close()
                    stage='independent_collection';packet=None;packet_dir=None
                    for attempt in range(config.get('max_collection_attempts',1)):
                        packet_dir=new_directory(out/f'collection-{attempt+1:02d}')
                        packet=collect(browser,original,subject,plan,certificate,policy,environment,read(case/'input.json'),packet_dir,sha(preparation/'acquisition_plan.json'),collector_config=config)
                        record(stage,packet['collector_status'],attempt=attempt+1)
                        # Retry only transient acquisition exceptions, not unsupported/ambiguous identities.
                        if not any('acquisition_error' in x for x in packet['scenario_outcomes']):break
                    stage='deterministic_evaluation'
                    rows=evaluate_facts(compiled,plan,packet)
                    rows=apply_condition_transform(config,release,compiled,plan,packet,rows)
                    for row in rows:validate_contract('condition_result',row)
                    write(out/'deterministic_verdicts.json',rows);record(stage,'COMPLETE')
                    stage='api_judge';judge_config={**read(runtime/'judge_config.json'),'partition_plan':read(runtime/'judge_partition_plan.json')}
                    if cost_client is not None:cost_client.stage=stage
                    if judge_protocol in ('light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'):
                        judge_config=effective_config({**judge_config,'judge_protocol':judge_protocol})
                        if judge_protocol=='light-judge/1.2.2':
                            from .light_judge_v1_2_2 import active_prompt
                            PROMPT_SHA256=active_prompt(judge_config)[1]
                        elif judge_protocol=='light-judge/1.2.1':
                            from .light_judge_v1_2_1 import PROMPT_SHA256
                        elif judge_protocol=='light-judge/1.2':
                            from .light_judge_v1_2 import PROMPT_SHA256
                        elif judge_protocol=='light-judge/1.1':
                            from .light_judge_v1_1 import PROMPT_SHA256
                        else:
                            from .light_judge import PROMPT_SHA256
                        manifest['judge']={'model':judge_config.get('model'),'protocol':judge_protocol,
                                           'prompt_sha256':PROMPT_SHA256}
                    if api_diagnostic:
                        judge_config={**judge_config,'enabled':True,'status':'DIAGNOSTIC_OVERRIDE_NOT_FORMAL'}
                    write(out/'effective_judge_config.json',judge_config)
                    from .judge_execution import execute
                    rows,judge_execution=execute(plan,packet,rows,packet_dir,out/'judge',judge_config,max_judge_evidence,client=cost_client)
                    record(stage,'EXECUTED' if judge_config['enabled'] else 'DISABLED',**judge_execution)
            finally:
                browser.close()
        stage='source_postflight'
        releases.validate(release_path)
        if sha(path)!=subject['output_sha256']:raise ValueError('original subject changed during run')
        if subject_manifest:
            current_subject,current_path=subject_identity(release,case,subject_manifest)
            if current_subject!=subject or current_path!=path:raise ValueError('subject provenance changed during run')
        record(stage,'PASS')
        stage='aggregation'
        publication={'enabled':subject['subject_kind']=='model_output','release_ready':release['publication_ready'],
            'identity_valid':True,'environment_valid':environment.get('status')=='PASS',
            'subject_kind':subject['subject_kind'],'subject_sha256':subject['output_sha256']}
        if 'packet' in locals() and packet:
            dependency_plan=read(runtime/'dependency_plan.json')
            branches=adapt_branches(compiled,plan,packet,rows,dependency_plan)
            rows=branches['condition_rows']
            binding=bind_dependencies(compiled,plan,packet,rows,dependency_plan)
            binding['dependencies']=branches['dependencies']+binding['dependencies']
            binding['audit']=branches['audit']+binding['audit']
            binding['judge_branches']=branches['judge_branches']
        else:
            binding={'dependencies':[],'audit':[],'limitations':['No collection after fatal/unresolved G1.']}
        write(out/'dependency_bindings.json',binding)
        scoring_policy=policy['scoring_policy']
        result=aggregate(compiled,rows,gates,publication=publication,dependencies=binding['dependencies'],scoring_policy=scoring_policy)
        # DEC-038: grade each confirmed FAIL Evidence once, then score by severity.
        failed=[c for r in result['requirements'] for c in r['conditions'] if c.get('mandatory',True) and c['verdict']=='FAIL']
        severities={}
        if failed:
            stage='severity'
            if cost_client is not None:cost_client.stage=stage
            from .severity import grade as grade_severity
            severity_config=judge_config if 'judge_config' in locals() else {**read(runtime/'judge_config.json'),'enabled':False}
            bundle=grade_severity(compiled,failed,packet if 'packet' in locals() else None,
                                  packet_dir if 'packet_dir' in locals() else None,severity_config,out/'severity',
                                  call=(lambda prompt,images:cost_client.request(prompt,images,3000)) if cost_client else None)
            severities={r['evidence_id']:r for r in bundle['results']}
            record(stage,bundle['status'],failed_evidence=len(failed),api_calls=bundle.get('api_calls'))
            stage='aggregation'
            result=aggregate(compiled,rows,gates,publication=publication,dependencies=binding['dependencies'],
                             severities=severities,scoring_policy=scoring_policy)
        if subject.get('experiment_mode')=='DEC-030':
            result['experiment_mode']='DEC-030'
            result['experiment_status']='COMPLETE' if not result.get('unresolved') and all(r.get('verdict')!='UNRESOLVED' and not r.get('unresolved_atoms') for r in rows) and all(g['verdict']!='UNRESOLVED' for g in gates) else 'INCOMPLETE'
            result['formal_score']=None
        write(out/'evidence_verdicts.json',rows)
        write(out/'score_result.json',result)
        write(out/'requirement_results.json',result['requirements'])
        write(out/'attribution.json',result['attribution'])
        manifest.update(state='COMPLETED',finished_at=now(),formal_score=result.get('formal_score'),
                        publication_status=result.get('publication_status'))
        record(stage,'COMPLETE')
        return result
    except Exception as exc:
        detail=error_record(exc,local=True)
        manifest.update(state='UNRESOLVED',failed_stage=stage,error=detail,finished_at=now(),formal_score=None)
        if compiled:
            result=aggregate(compiled,rows or missing_rows(compiled,'Evaluator stage failed: '+stage),gates,
                publication={'enabled':False,'release_ready':False,'identity_valid':False,'environment_valid':False},
                scoring_policy=policy['scoring_policy'])
        else:
            result={'publication_status':'UNRESOLVED','formal_score':None,'diagnostics':None}
        result['runtime_error']={'stage':stage,**detail}
        result['formal_score']=None
        write(out/'score_result.json',result);write(out/'run_manifest.json',manifest)
        return result
    finally:
        if cost_client is not None:cost_client.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--gt-diagnostic',action='store_true');mode.add_argument('--subject-manifest',type=Path);mode.add_argument('--fixture',type=Path)
    mode.add_argument('--existing-output',type=Path,help='DEC-030: evaluate a current file, without inventing generation provenance')
    parser.add_argument('--model-id')
    parser.add_argument('--api-diagnostic',action='store_true');parser.add_argument('--max-judge-evidence',type=int)
    args=parser.parse_args()
    result=run(args.release,args.out,args.subject_manifest,args.fixture,args.api_diagnostic,args.max_judge_evidence,args.existing_output,args.model_id)
    print(json.dumps({'publication_status':result.get('publication_status'),'formal_score':result.get('formal_score'),
                      'runtime_error':result.get('runtime_error'),'out':str(args.out)},ensure_ascii=False))
    raise SystemExit(1 if result.get('runtime_error') else 0)
