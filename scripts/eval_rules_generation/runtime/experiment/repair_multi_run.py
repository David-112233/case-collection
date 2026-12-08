"""Append stable-fact completion and bounded retries of failed API transports.

Successful observations are immutable. Retry requests retain their exact prior
fact and image identities; new captures only complete previously unknown facts.
"""
from __future__ import annotations

import argparse
import copy
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from ..common import ROOT, read, write, sha, fingerprint, new_directory, now
from ..aggregate_scores import aggregate
from .multi_deterministic import evaluate as deterministic
from ..api_judge import BudgetedClient, merge_verdict
from ...preparation import evidence_packet
from ...preparation.multi_case import handoff
from ...preparation.multi_case.compat import isolated
from ...preparation.multi_case.coverage import audit_steps
from .multi_judge import call_judge, make_request, judge_condition, apply_result, unknown, add_reduction_context
from .multi_handoff import scoped_handoff
from .large_packet import read_packet,read_packet_ancestry

TECHNICAL = {'JSONDecodeError', 'TransportError', 'TimeoutError', 'ConnectionError'}


def ancestors(parent):
    seen = set(); current = Path(parent).resolve()
    while current not in seen:
        seen.add(current); yield current
        manifest = read(current/'run_manifest.json')
        if not manifest.get('parent_run'): return
        current = Path(manifest['parent_run']).resolve()
    raise ValueError('Judgment parent cycle')


def original_judge_directory(parent, eid):
    for path in ancestors(parent):
        candidate = path/'judge'/eid
        if (candidate/'result.json').exists(): return candidate
    return None


def technical_failure(directory):
    """Do not retry a substantive insufficiency or a successfully parsed result."""
    directory = Path(directory)
    if not (directory/'request.json').exists(): return False
    attempts = [read(p) for p in sorted(directory.glob('attempt-*.json'))]
    if not attempts or any(a.get('validation') == 'PASS' for a in attempts): return False
    return attempts[-1].get('error', {}).get('error_type') in TECHNICAL


def capacity_failure(directory):
    path=Path(directory)
    return ((path/'request.json').exists() and (path/'result.json').exists()
            and read(path/'result.json').get('reason','').startswith('EVAL-REQUEST-LIMIT:'))


def reference_contract_failure(directory):
    path=Path(directory)
    attempts=[read(p) for p in sorted(path.glob('attempt-*.json'))]
    if not (path/'request.json').exists() or not attempts or any(a.get('validation')=='PASS' for a in attempts):return False
    error=attempts[-1].get('error',{})
    return error.get('error_type')=='ValueError' and error.get('reason','').startswith((
        'sufficient unit lacks its own observation citation:', 'coverage must contain exact unit_ids once:'))


def original_window_request(part):
    part=Path(part);seen=set()
    while part.resolve() not in seen:
        seen.add(part.resolve())
        if (part/'request.json').exists():return read(part/'request.json')
        replay=part.parent/'replay_manifest.json'
        if not replay.exists():break
        part=Path(read(replay)['parent_judge_directory'])/part.name
    raise ValueError('Original immutable window request cannot be located')


def replay_images(request, packet):
    assets = {a['asset_id']:a for a in packet['assets']}; result = [];attachments={}
    for requested in request.get('assets', []):
        asset = assets[requested['asset_id']]
        if any(asset.get(key) != requested.get(key) for key in ('sha256', 'sample_id', 'kind')):
            raise ValueError('An original API image identity changed')
        attachment=requested.get('path')
        if attachment in attachments:
            if attachments[attachment].get('sha256')!=asset.get('sha256'):
                raise ValueError('Shared image attachment has inconsistent original bytes')
        else:
            attachments[attachment]=asset;result.append(asset)
    return result


def replay_condition(prior, old_result, envelope, condition, packet, capture, out, config, client):
    """Retry only technically failed windows; reuse every accepted window."""
    prior, out = Path(prior), Path(out)
    parts = sorted(prior.glob('part-*'))
    retries = [p for p in parts if technical_failure(p) or capacity_failure(p)]
    retry_reduction = technical_failure(prior/'reduction') or capacity_failure(prior/'reduction') or reference_contract_failure(prior/'reduction')
    if not retries and not retry_reduction: return old_result, 'REUSED'
    out.mkdir(parents=True, exist_ok=False)
    answers = []; actions = []
    for part in parts:
        if part in retries:
            request = read(part/'request.json')
            result = call_judge(request, replay_images(request, packet), capture,
                                out/part.name, config, client)
            actions.append({'part':part.name, 'action':'EXACT_REQUEST_RETRY',
                            'original_request':str((part/'request.json').resolve()),
                            'request_sha256':fingerprint(request)})
        else:
            result = read(part/'result.json')
            write(out/part.name/'result.json', result)
            actions.append({'part':part.name, 'action':'REUSED_UNCHANGED',
                            'source':str((part/'result.json').resolve())})
        answers.append(result)
    if len(answers) == 1:
        result = answers[0]
    elif not answers or any(not a.get('coverage') for a in answers):
        result = unknown(condition['evidence_id'], 'At least one complete sample window remains unevaluated',
                         [{'part':i+1, 'reason':a['reason']} for i,a in enumerate(answers) if not a.get('coverage')])
    else:
        if not retries and retry_reduction:
            request = read(prior/'reduction/request.json')
            add_reduction_context(request,[original_window_request(p) for p in parts])
            actions.append({'part':'reduction', 'action':'RETRY_WITH_EXPLICIT_ORIGINAL_UNIT_MAPPING'})
        else:
            # Reduction gets all original-window observations and their exact
            # original scope. Supplemented static IDs must not alter this scope.
            requests = [original_window_request(p) for p in parts]
            request = copy.deepcopy(requests[0]); request['mode'] = 'reduce_windows'
            request.pop('samples', None); request.pop('shared_facts', None); request['assets'] = []
            units = {}; references = []
            for original in requests:
                references.extend(original['allowed_evidence_refs'])
                for unit in original['target_state_units']:
                    key = (unit['target'], unit['state'])
                    if key not in units: units[key] = copy.deepcopy(unit)
                    else:
                        if units[key]['member_ids'] != unit['member_ids']:
                            raise ValueError('Original window scopes disagree')
                        units[key]['allowed_evidence_refs'] = list(dict.fromkeys(
                            units[key]['allowed_evidence_refs'] + unit['allowed_evidence_refs']))
            request['target_state_units'] = [{**u, 'unit_id':'u'+str(i)} for i,u in enumerate(units.values())]
            request['allowed_evidence_refs'] = list(dict.fromkeys(references))
            request['window_observations'] = answers
            add_reduction_context(request,requests)
            request['reduction_boundary'] = 'Complete original sample windows retained; insufficient cross-window relations remain unresolved.'
            actions.append({'part':'reduction', 'action':'REDUCE_COMPLETE_WINDOW_RESULTS'})
        result = call_judge(request, [], capture, out/'reduction', config, client)
        inherited = [{'part':i+1, 'gap':g} for i,a in enumerate(answers) for g in a.get('independent_unresolved', [])]
        result['independent_unresolved'] += inherited
        if inherited and result['verdict'] == 'PASS': result['verdict'] = 'UNRESOLVED'
    write(out/'replay_manifest.json', {'parent_judge_directory':str(prior.resolve()), 'actions':actions})
    if (prior/'partition_manifest.json').exists():
        write(out/'partition_manifest.json', read(prior/'partition_manifest.json'))
    write(out/'result.json', result)
    return result, 'TECHNICAL_RETRY'


def merge_deterministic(old, new):
    """Only previously unknown deterministic atoms may change."""
    row = copy.deepcopy(new); old_atoms = {a['atom_id']:a for a in old['atoms']}
    for index, atom in enumerate(row['atoms']):
        previous = old_atoms.get(atom['atom_id'])
        if atom['atom_id'] != 'J1' and previous and previous['verdict'] in {'PASS','FAIL','NOT_APPLICABLE'}:
            row['atoms'][index] = copy.deepcopy(previous)
    if old.get('independent_unresolved'): row['independent_unresolved'] = copy.deepcopy(old['independent_unresolved'])
    return row


def attach_judge(row, result, previous):
    direct_fail = any(a['atom_id'] != 'J1' and a['verdict'] == 'FAIL' for a in row['atoms'])
    if row.get('judge_mode') == 'fallback' and direct_fail:
        row['prior_judge_result'] = result
        row['judge_reuse_status'] = 'NOT_APPLIED: deterministic FAIL takes precedence over optional fallback'
        row['atoms'] = [a for a in row['atoms'] if a['atom_id'] != 'J1']
        row['verdict'] = merge_verdict([a['verdict'] for a in row['atoms']])
        return row
    row = apply_result(row, result)
    old_judge = next((a for a in previous['atoms'] if a['atom_id'] == 'J1'), None)
    new_judge = next(a for a in row['atoms'] if a['atom_id'] == 'J1')
    if old_judge and previous.get('judge_result') == result:
        # Exact prior API fact attribution remains valid; no new same-fact guess.
        if old_judge.get('fact_ids'): new_judge['fact_ids'] = copy.deepcopy(old_judge['fact_ids'])
        # Reusing a confirmed causal result cannot turn it into a direct
        # observation (which would permit incorrect Gate fact deduplication).
        for field in ('model_dependency_failure','dependency_policy_version','upstream',
                      'before_dependency_policy','dependency_resolution','observed_fact'):
            if field in old_judge:new_judge[field]=copy.deepcopy(old_judge[field])
    return row


def verify_supplement_ancestry(packet,capture,expected_sha):
    """Permit several immutable supplements, checking each declared parent."""
    current=packet;directory=Path(capture);seen=set();subject=packet['subject']
    while sha(directory/'evidence_packet.json')!=expected_sha:
        if directory in seen:raise ValueError('Supplement parent cycle')
        seen.add(directory);provenance=current.get('supplement_provenance',{})
        if not provenance.get('parent_capture_directory'):raise ValueError('Supplement does not extend the exact original capture')
        directory=Path(provenance['parent_capture_directory']).resolve()
        if sha(directory/'evidence_packet.json')!=provenance['parent_packet_sha256']:raise ValueError('Supplement parent packet changed')
        current=read_packet_ancestry(directory/'evidence_packet.json')
        if current['subject']!=subject:raise ValueError('Supplement chain subject changed')


def invalidated_conditions(plan, targets):
    targets=set(targets)
    return {c['evidence_id'] for c in plan['conditions']
            if targets.intersection(c.get('targets',[])+c.get('context_targets',[]))}


def repair(case, parent, capture, out, config, workers=2, invalidate_targets=()):
    case, parent, capture = [Path(p).resolve() for p in (case,parent,capture)]
    prior = read(parent/'run_manifest.json'); packet_path = capture/'evidence_packet.json'
    packet = read_packet(packet_path)
    verify_supplement_ancestry(packet,capture,prior['packet_sha256'])
    if packet['subject'] != prior['subject']: raise ValueError('Subject identity changed')
    compiled_path = Path(prior.get('compiled_eval_rules',prior.get('compiled_path')))
    plan_path = capture/'acquisition_plan.json'
    if not plan_path.exists():plan_path=Path(prior.get('acquisition_plan',prior.get('plan_path')))
    compiled = read(compiled_path); plan = read(plan_path)
    if sha(plan_path) != packet['plan_sha256'] or sha(case/'input.json') != compiled['sources']['input_sha256']:
        raise ValueError('Rule/plan source changed')
    if sha(capture/'original.html') != packet['subject']['output_sha256']: raise ValueError('Original subject changed')
    evidence_packet.validate_packet(packet,capture); audit = audit_steps(plan,packet)
    bounded = isolated(handoff.judge_handoff,original_judge_handoff=scoped_handoff,audit_steps=lambda *a:audit)
    out = new_directory(out)
    invalidated=invalidated_conditions(plan,invalidate_targets)
    if invalidate_targets and not invalidated:raise ValueError('Requested corrected targets are not used by this plan')
    manifest = {**copy.deepcopy(prior), 'state':'RUNNING', 'parent_run':str(parent),
        'parent_score_sha256':sha(parent/'score_result.json'),'capture_directory':str(capture),
        'packet_sha256':sha(packet_path),'acquisition_plan':str(plan_path),'plan_path':str(plan_path),
        'compiled_eval_rules':str(compiled_path),'judge_config':config,'started_at':now(),
        'revision_scope':'Complete unknown deterministic facts from measured stable capture; exact-request transport/JSON retries only; successful judgments reused',
        'source_hashes':{str(compiled_path):sha(compiled_path),str(plan_path):sha(plan_path)},
        'invalidated_targets':list(invalidate_targets),'invalidated_evidence_ids':sorted(invalidated)}
    if invalidated:manifest['revision_scope']='Corrected target identity invalidates every dependent Evidence result, including prior PASS/FAIL; other results reused.'
    write(out/'run_manifest.json',manifest)
    old_rows = {r['evidence_id']:r for r in read(parent/'evidence_verdicts.json')}
    rows = [r if r['evidence_id'] in invalidated else merge_deterministic(old_rows[r['evidence_id']],r)
            for r in deterministic(compiled,plan,packet)]
    write(out/'deterministic_results.json',rows)
    conditions = {c['evidence_id']:c for c in plan['conditions']}; client = BudgetedClient(config)
    actions = []
    def one(index,row):
        eid=row['evidence_id']; old=old_rows[eid]; result=old.get('judge_result'); action='REUSED'
        limits = handoff.condition_sampling_limits(plan,packet,eid)
        semantic = [g for g in limits if g.get('type') == 'SOURCE_SEMANTIC_QUESTION']
        if eid in invalidated:
            result=None;action='INVALIDATED_TARGET_IDENTITY'
            if row.get('judge_required'):
                envelope=bounded(plan,packet,eid,capture)
                result=judge_condition(envelope,conditions[eid],capture,out/'judge'/eid,config,client)
        elif semantic:
            result = unknown(eid,'Source semantic question remains pending; no new meaning inferred',semantic)
            action='SOURCE_QUESTION_PRESERVED'
        elif result is not None and result.get('verdict') == 'UNRESOLVED':
            directory=original_judge_directory(parent,eid)
            if directory:
                result,action=replay_condition(directory,result,None,conditions[eid],packet,capture,out/'judge'/eid,config,client)
            # An identity/acquisition repair can make a previously blocked
            # condition callable for the first time. It does not regrade an
            # earlier substantive API response or reuse a stale target scope.
            if action=='REUSED' and (directory is None or not list(directory.glob('part-*/request.json'))):
                envelope=bounded(plan,packet,eid,capture)
                if envelope['invoke_status']=='READY_FOR_SUFFICIENCY_VALIDATION':
                    result=judge_condition(envelope,conditions[eid],capture,out/'judge'/eid,config,client)
                    action='FIRST_JUDGMENT_AFTER_CAPTURE_COMPLETION'
        # An old capture blocked before any API call may now have the required
        # measured facts. This is its first judgment, never a retry of a verdict.
        if row.get('judge_required') and result is None:
            envelope=bounded(plan,packet,eid,capture)
            result=judge_condition(envelope,conditions[eid],capture,out/'judge'/eid,config,client)
            action='FIRST_JUDGMENT_AFTER_CAPTURE_COMPLETION'
        if result is not None: row=attach_judge(row,result,{'atoms':[]} if eid in invalidated else old)
        return index,row,{'evidence_id':eid,'action':action}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(one,i,row) for i,row in enumerate(rows)]
        for future in as_completed(futures):
            index,row,action=future.result();rows[index]=row;actions.append(action)
            write(out/'progress.json',{'completed':len(actions),'total':len(rows),'api_calls':client.calls,'last_evidence':row['evidence_id']})
    gates=read(parent/'gate_results.json')
    repaired_ids={a['evidence_id'] for a in actions if a['action'] in {'TECHNICAL_RETRY','FIRST_JUDGMENT_AFTER_CAPTURE_COMPLETION'}}
    new_observations=any(r['evidence_id'] in repaired_ids and r.get('judge_result')!=old_rows[r['evidence_id']].get('judge_result') for r in rows)
    unresolved_gates={g['gate_id'] for g in gates if (invalidated or g['verdict']=='UNRESOLVED') and g['gate_id'] not in {'G1','G2','G3','G4'}}
    if (new_observations or invalidated) and unresolved_gates:
        from .case_gates import judge_case_gates
        gate_compiled=copy.deepcopy(compiled)
        gate_compiled['quality_gate']=[g for g in compiled['quality_gate'] if g['id'] in unresolved_gates]
        adapted=judge_case_gates(gate_compiled,rows,gates,packet,capture,config,out/'case_gates',call=client)
        rows=adapted['condition_rows'];by_id={g['gate_id']:g for g in adapted['gates']}
        gates=[by_id.get(g['gate_id'],g) for g in gates]
        write(out/'case_gate_adaptation.json',adapted)
    score=aggregate(compiled,rows,gates,publication={'enabled':False,'subject_kind':packet['subject']['subject_kind'],
        'subject_sha256':packet['subject']['output_sha256'],'identity_valid':True,'environment_valid':packet['environment_check']['status']=='PASS'})
    score.update(experiment_mode='DEC-030',experiment_status='INCOMPLETE' if score['unresolved'] or score['validation_errors'] else 'COMPLETE',formal_score=None,formal_final_score=None)
    if (sha(packet_path)!=manifest['packet_sha256'] or sha(compiled_path)!=manifest['source_hashes'][str(compiled_path)]
            or sha(plan_path)!=packet['plan_sha256'] or sha(capture/'original.html')!=packet['subject']['output_sha256']):
        raise ValueError('Source changed during supplement judgment')
    write(out/'revision_actions.json',actions);write(out/'evidence_verdicts.json',rows);write(out/'gate_results.json',gates)
    write(out/'requirement_results.json',score['requirements']);write(out/'attribution.json',score['attribution'])
    manifest.update(state='COMPLETED',finished_at=now(),revision_api_calls=client.calls)
    write(out/'run_manifest.json',manifest);write(out/'score_result.json',score)
    return score


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('case','parent','capture','out','config'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--invalidate-targets',nargs='*',default=[]);args=parser.parse_args()
    result=repair(args.case,args.parent,args.capture,args.out,read(args.config),args.workers,args.invalidate_targets)
    print('STABLE_JUDGMENT_DONE',result['case_id'],len(result['unresolved']),flush=True)


if __name__=='__main__':main()
