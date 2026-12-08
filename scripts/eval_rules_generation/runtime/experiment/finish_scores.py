"""Resume-safe API severity and reports for explicit completed functional runs.

This entry reads JSON facts and immutable source rules, never model HTML. Each
FAIL has its own cache and at most four attempts. An interrupted, incomplete
cache is reported as unresolved rather than silently obtaining four new tries.
"""
from __future__ import annotations

import argparse
import copy
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import time

from ..common import read, write, sha, fingerprint, now, error_record
from .severity import grade_failed_evidence, build_request, VERSION as SEVERITY_VERSION
from .report import build_run_report, write_run_report, write_experiment_summary
from .large_packet import read_packet

HERE = Path(__file__).resolve().parent
VERSION = 'experimental-score-finisher/1.0'


def _effective_run(initial):
    """Follow only explicit completed parent_run successors; no newest-file guess."""
    initial = Path(initial).resolve(); current = initial; visited = {current}
    candidates = [p for p in initial.parent.glob(initial.name+'_*') if p.is_dir() and (p/'score_result.json').exists() and (p/'run_manifest.json').exists()]
    while True:
        children = []
        for path in candidates:
            parent = read(path/'run_manifest.json').get('parent_run')
            if parent and Path(parent).resolve() == current: children.append(path.resolve())
        if len(children)>1: raise ValueError('Multiple completed successors for one functional run; select an explicit run_directory.')
        if not children:return current
        current = children[0]
        if current in visited:raise ValueError('Functional parent_run cycle.')
        visited.add(current)


def _pending_identity_correction(current):
    """An explicitly invalidated parent stays historical while its child runs."""
    current=Path(current).resolve();pending=[]
    for path in current.parent.glob('*_judged*'):
        manifest=path/'run_manifest.json'
        if not path.is_dir() or not manifest.exists() or (path/'score_result.json').exists():continue
        value=read(manifest);parent=value.get('parent_run')
        if parent and Path(parent).resolve()==current and value.get('invalidated_evidence_ids'):
            pending.append({'run_directory':str(path.resolve()),'state':value.get('state'),
                'invalidated_evidence_ids':value['invalidated_evidence_ids']})
    return pending


def load_tasks(manifest_path):
    manifest = read(manifest_path)
    items = manifest['items'] if isinstance(manifest, dict) else manifest
    seen = set(); tasks = []
    for item in items:
        key = (item['case_id'], item['model_id'])
        if key in seen:
            raise ValueError('Duplicate case/model identity in the explicit cohort.')
        seen.add(key)
        if not item.get('output_sha256'):
            raise ValueError('Every cohort subject needs its output SHA-256.')
        # The path identifies its case folder; the output file is never opened.
        case = Path(item['case_directory']) if item.get('case_directory') else Path(item['output_path']).parent
        run = Path(item.get('run_directory') or case/'evaluation_runtime'/'experiment_v1'/(item['model_id']+'_judged'))
        effective=_effective_run(run)
        task={**item, 'case_directory':str(case.resolve()), 'run_directory':str(effective)}
        pending=_pending_identity_correction(effective)
        if pending:task['pending_identity_corrections']=pending
        tasks.append(task)
    return tasks


def source_inventory(compiled, plan):
    contexts = {}; dimensions = {}
    for req in compiled['requirements']:
        for condition in req['conditions']:
            eid = req['id']+'.'+condition['id']
            if eid in contexts:
                raise ValueError('Duplicate compiled Evidence identity.')
            dimensions[eid] = req['dimension']
            contexts[eid] = {'requirement_id':req['id'], 'dimension':req['dimension'],
                'source_condition':condition['source_check'], 'requirement_description':req.get('description')}
    planned = {c['evidence_id']:c for c in plan['conditions']}
    if len(planned) != len(plan['conditions']) or set(planned) != set(contexts):
        raise ValueError('Compiled and acquisition Evidence inventories differ.')
    for eid, context in contexts.items():
        p = planned[eid]
        if p['source_check'] != context['source_condition'] or p['requirement_id'] != context['requirement_id'] or p['dimension'] != context['dimension']:
            raise ValueError('Compiled and acquisition original condition identities differ: '+eid)
    return contexts, dimensions


def effective_rows(legacy, contexts):
    rows = []
    for requirement in legacy['requirements']:
        rid = requirement['requirement_id']
        for value in requirement['conditions']:
            row = copy.deepcopy(value)
            if row.get('requirement_id', rid) != rid:
                raise ValueError('Effective Requirement/condition identities differ.')
            row['requirement_id'] = rid
            eid = row['evidence_id']
            if eid not in contexts or contexts[eid]['requirement_id'] != rid:
                raise ValueError('Effective Evidence is absent from original source inventory.')
            rows.append(row)
    if len(rows) != len(contexts) or {r['evidence_id'] for r in rows} != set(contexts):
        raise ValueError('Effective functional rows must cover the entire original inventory.')
    return rows


def _source_path(manifest, key, fallback):
    value = manifest.get(key, fallback)
    if isinstance(value, dict): value = value.get('path')
    if not value: raise ValueError('Functional run does not identify '+key)
    path = Path(value).resolve()
    expected = manifest.get(key+'_sha256')
    expected = manifest.get('source_hashes',{}).get(str(path),expected)
    record = manifest.get(key)
    if isinstance(record, dict): expected = record.get('sha256', expected)
    if expected and sha(path) != expected:
        raise ValueError('Functional source changed after its run: '+key)
    return path


def _visual_for(task, visual_path):
    if not Path(visual_path).exists(): return None
    data = read(visual_path); items = data['items'] if isinstance(data, dict) else data
    matches = [v for v in items if (v.get('case_id'),v.get('model_id')) == (task['case_id'],task['model_id'])]
    if not matches: return None
    if len(matches) != 1 or matches[0].get('output_sha256') != task['output_sha256']:
        raise ValueError('Visual rating identity is ambiguous or differs from the functional subject.')
    return matches[0]


def _load_inputs(task, packet_cache=None):
    run = Path(task['run_directory']); case = Path(task['case_directory'])
    legacy_path = run/'score_result.json'
    if not legacy_path.exists(): return None
    manifest_path = run/'run_manifest.json'
    if not manifest_path.exists(): raise ValueError('Finished functional run needs run_manifest.json provenance.')
    manifest = read(manifest_path)
    capture = _source_path(manifest, 'capture_directory', None)
    compiled_path = _source_path(manifest, 'compiled_eval_rules', case/'evaluation_preparation/v1/compiled_eval_rules.json')
    plan_path = _source_path(manifest, 'acquisition_plan', case/'evaluation_preparation/v1/acquisition_plan.json')
    packet_path = manifest.get('evidence_packet') or manifest.get('evidence_package')
    if isinstance(packet_path,dict): packet_path = packet_path.get('path')
    if packet_path:
        packet_path = Path(packet_path)
    else:
        options = [capture/'evidence_packet.json',capture/'evidence_package.json',capture/'collection-01/evidence_package.json']
        found = [p for p in options if p.exists()]
        if len(found) != 1: raise ValueError('Functional run needs an unambiguous original evidence packet.')
        packet_path = found[0]
    packet_cache={} if packet_cache is None else packet_cache
    packet_key=str(packet_path.resolve())
    if packet_key not in packet_cache:packet_cache[packet_key]=read_packet(packet_path)
    packet = packet_cache[packet_key]
    expected_packet = manifest.get('source_hashes',{}).get(str(packet_path.resolve()),manifest.get('packet_sha256'))
    if expected_packet and sha(packet_path) != expected_packet:
        raise ValueError('Functional evidence packet changed after its run.')
    subject = packet['subject']
    for key in ('case_id','model_id','output_sha256'):
        if subject.get(key) != task[key]: raise ValueError('Functional subject differs from explicit cohort: '+key)
    if subject.get('subject_kind') != 'model_output': raise ValueError('This cohort only accepts original model-output runs.')
    compiled = read(compiled_path); plan = read(plan_path)
    contexts, dimensions = source_inventory(compiled,plan)
    legacy = read(legacy_path); rows = effective_rows(legacy,contexts)
    provenance = {'score_result':str(legacy_path),'score_result_sha256':sha(legacy_path),
        'compiled_eval_rules':str(compiled_path),'compiled_eval_rules_sha256':sha(compiled_path),
        'acquisition_plan':str(plan_path),'acquisition_plan_sha256':sha(plan_path),
        'packet':str(packet_path),'packet_sha256':sha(packet_path),
        'run_manifest':str(manifest_path),'run_manifest_sha256':sha(manifest_path)}
    supplement_path=case/'evaluation_runtime/experiment_v1/severity_context_overrides.json'
    supplement_pointer=supplement_path.with_name('severity_context_current.json')
    if supplement_pointer.exists():
        pointer=read(supplement_pointer);supplement_path=Path(pointer['path']).resolve()
        if not supplement_path.is_relative_to(case/'evaluation_runtime/experiment_v1') or sha(supplement_path)!=pointer['sha256']:
            raise ValueError('Severity supplement revision is outside its case or changed.')
    if supplement_path.exists():
        supplements=read(supplement_path).get('subjects',{}).get(subject['output_sha256'],{})
        for eid,supplement in supplements.items():
            row=next((r for r in rows if r['evidence_id']==eid),None)
            if row is None or row['verdict']!='FAIL':raise ValueError('Severity supplement may address only an existing FAIL.')
            if supplement['source_condition_sha256']!=fingerprint(contexts[eid]['source_condition']):raise ValueError('Severity supplement source condition changed.')
            prior_path=Path(supplement['prior_result']).resolve()
            if not prior_path.is_relative_to(case/'evaluation_runtime/experiment_v1/experimental_severity_cache'):raise ValueError('Severity supplement prior result must belong to this case cache.')
            if sha(prior_path)!=supplement['prior_result_sha256']:raise ValueError('Prior severity supplement result changed.')
            prior=next(r for r in read(prior_path)['results'] if r['evidence_id']==eid)
            prior_attempts=prior.get('attempt_count',0);prior_paths={prior_path};prior_hashes=[supplement['prior_result_sha256']]
            for record in supplement.get('additional_prior_results',[]):
                path=Path(record['path']).resolve()
                if path in prior_paths or not path.is_relative_to(case/'evaluation_runtime/experiment_v1/experimental_severity_cache') or sha(path)!=record['sha256']:
                    raise ValueError('Additional prior severity attempts must be unique unchanged case records.')
                previous=next(r for r in read(path)['results'] if r['evidence_id']==eid)
                if previous['status']!='UNRESOLVED' and not (previous['status']=='SCORED' and supplement.get('review_of_scored_result') is True and supplement.get('visual_scope') and supplement.get('prior_scope_issue')):
                    raise ValueError('Do not retry successfully graded Evidence without an explicit target-scope review.')
                prior_attempts+=previous.get('attempt_count',0);prior_paths.add(path);prior_hashes.append(record['sha256'])
            limit=supplement['max_new_attempts']
            repaired=supplement.get('payload_repair')=='failed-partition-leaves/1.0' and supplement.get('authorization')
            format_recovery=supplement.get('format_recovery')=='json-string-escaping/1.0' and supplement.get('authorization')
            if prior['status']!='UNRESOLVED' or type(limit) is not int or limit<1 or (limit!=1 if format_recovery else limit>3 if repaired else prior_attempts+limit>4):
                raise ValueError('Only unresolved severity may receive a supplement, within four total attempts.')
            if format_recovery:
                records=[read(path) for path in prior_path.parent.rglob('attempt-*.json')]
                if not records or any(r.get('error',{}).get('error_type')!='JSONDecodeError' for r in records):
                    raise ValueError('Format recovery requires only preserved JSON parse failures.')
                if supplement['severity_asset_refs'] or _cache_fact_match(prior_path,row,contexts[eid],packet) is not True:
                    raise ValueError('Format recovery cannot change failure facts or add images.')
            context={**contexts[eid],'severity_asset_refs':supplement['severity_asset_refs'],
                'supplemental_attempt_limit':limit,'supplemental_reason':supplement['reason'],
                'prior_severity_result_sha256':supplement['prior_result_sha256'],
                'prior_attempt_count':prior_attempts,'prior_result_hashes':prior_hashes}
            if supplement.get('visual_scope'):
                context.update(visual_scope=copy.deepcopy(supplement['visual_scope']),prior_scope_issue=supplement.get('prior_scope_issue'))
            context['supplement_revision_sha256']=fingerprint(supplement)
            if repaired:context['payload_repair']=supplement['payload_repair']
            if format_recovery:context['format_recovery']=supplement['format_recovery']
            request=build_request(row,context,packet)
            if (not context['severity_asset_refs'] and not format_recovery) or not set(context['severity_asset_refs'])<=set(request['allowed_evidence_refs']):raise ValueError('Severity supplement images must be original confirmed-failure references.')
            contexts[eid]=context
        if supplements:provenance.update(severity_context_overrides=str(supplement_path),severity_context_overrides_sha256=sha(supplement_path))
    return rows,contexts,dimensions,legacy,packet,packet_path.parent,subject,provenance


def _impact_input(value):
    if isinstance(value,dict):return {k:_impact_input(v) for k,v in value.items() if k!='fact_ids'}
    if isinstance(value,list):return [_impact_input(v) for v in value]
    return value


def _severity_key(row, context, packet, config):
    grading_config = {k:config.get(k) for k in ('model','accepted_response_models','provider','temperature')}
    try:
        request=build_request(row,context,packet)
        impact={k:_impact_input(request[k]) for k in ('source_condition','requirement_description','failure_facts','observed_member_summary','original_judge_reason')}
        samples={s['sample_id']:s for s in packet.get('samples',[])}
        assets={a['asset_id']:a for a in packet.get('assets',[])}
        refs={}
        for ref in request['allowed_evidence_refs']:
            if ref.startswith('sample:'): value=samples[ref[7:]]
            elif ref.startswith('asset:'):value={k:v for k,v in assets[ref[6:]].items() if k!='path'}
            elif ref.startswith('resolution:') and ref[11:] in packet.get('resolution',{}).get('targets',{}):value=packet['resolution']['targets'][ref[11:]]
            else:value=packet  # Unknown reference schemes cannot safely reuse across packets.
            refs[ref]=fingerprint(value)
    except ValueError:
        impact=_impact_input(row);refs={'unvalidated_packet':fingerprint(packet)}
    return fingerprint({'impact':impact,'context':context,'referenced_observations':refs,
        'config':grading_config,'subject':packet['subject'],'protocol':SEVERITY_VERSION})


def _legacy_cache_key(row, context, packet, config):
    return fingerprint({'row':_impact_input(row),'context':{row['evidence_id']:context},
        'config':{k:config.get(k) for k in ('model','accepted_response_models','provider','temperature')},
        'subject':packet['subject'],'packet_identity':fingerprint(packet),'protocol':SEVERITY_VERSION})


def _cache_fact_match(result_path,row,context,packet):
    """A legacy key alone cannot certify the facts actually sent by older code."""
    value=read(result_path)
    origin=Path(value.get('reused_from',result_path)).parent
    result=next((v for v in value.get('results',[]) if v.get('evidence_id')==row['evidence_id']),None)
    if result is None or not result.get('artifact_directory'):return None
    path=origin/result['artifact_directory']/'request.json'
    if not path.exists():return None
    try:current=build_request(row,context,packet)
    except ValueError:return None
    previous=read(path)
    fields=('source_condition','requirement_description','failure_facts','observed_member_summary','original_judge_reason','visual_scope')
    return fingerprint({k:_impact_input(previous.get(k)) for k in fields})==fingerprint({k:_impact_input(current.get(k)) for k in fields})


def _cached_severity(rows, contexts, packet, packet_dir, config, cache, *, call=None, previous_inputs=()):
    results = []; calls = 0; reused = 0; interrupted = []
    for row in rows:
        if row['verdict'] != 'FAIL': continue
        eid = row['evidence_id']; context = {eid:contexts[eid]}
        identity = _severity_key(row,contexts[eid],packet,config)
        directory = cache/identity; result_path = directory/'severity_results.json'
        if result_path.exists() and _cache_fact_match(result_path,row,contexts[eid],packet) is False:
            # Preserve the old incorrectly migrated record; corrected payloads
            # have a separate cache, never inherit a generic-summary judgment.
            identity=fingerprint({'impact_key':identity,'actual_request_facts_required':'failed-partition-leaves/1.0'})
            directory=cache/identity;result_path=directory/'severity_results.json'
        guard_path=None
        if contexts[eid].get('supplement_revision_sha256'):
            guard_path=cache.parent/'severity_supplement_attempts'/fingerprint({'subject':packet['subject'],'evidence_id':eid,'revision':contexts[eid]['supplement_revision_sha256']})
            if guard_path.exists() and read(guard_path)['impact_key']!=identity:
                results.append({'evidence_id':eid,'requirement_id':row['requirement_id'],'condition_verdict':'FAIL',
                    'status':'UNRESOLVED','deduction':None,'level':None,'reason':'The bounded supplemental attempt was already consumed for different impact inputs; no automatic extra API calls.',
                    'evidence_refs':[],'attempt_count':0,'supplement_attempt_record':str(guard_path)})
                continue
        if not directory.exists():
            # Migrate completed older cache records only after comparing the
            # exact impact inputs and each cited original observation, not a
            # whole-packet hash that changes when unrelated evidence is added.
            origins=iter([(rows,contexts,packet)])
            from itertools import chain
            origins=chain(origins,previous_inputs() if callable(previous_inputs) else previous_inputs)
            for old_rows,old_contexts,old_packet in origins:
                old_row=next((r for r in old_rows if r.get('evidence_id')==eid and r.get('verdict')=='FAIL'),None)
                if old_row is None or eid not in old_contexts:continue
                if _severity_key(old_row,old_contexts[eid],old_packet,config)!=identity:continue
                old_path=cache/_legacy_cache_key(old_row,old_contexts[eid],old_packet,config)/'severity_results.json'
                if old_path.exists():
                    value=read(old_path)
                    if value['results'][0]['status'] in {'SCORED','UNRESOLVED'} and _cache_fact_match(old_path,row,contexts[eid],packet) is True:
                        value['reused_from']=str(old_path);write(result_path,value)
                        break
        if result_path.exists():
            value = read(result_path); reused += 1
        elif directory.exists():
            # Do not replay an unknown number of network attempts after a crash.
            partial = list(directory.glob('*/result.json'))
            if len(partial) == 1:
                value = {'results':[read(partial[0])], 'api_calls':0}
                reused += 1
            else:
                interrupted.append(eid)
                value = {'results':[{'evidence_id':eid,'requirement_id':row['requirement_id'],
                    'condition_verdict':'FAIL','status':'UNRESOLVED','deduction':None,'level':None,
                    'reason':'Interrupted severity call cache; preserved for explicit recovery without automatic extra attempts.',
                    'evidence_refs':[], 'attempt_count':len(list(directory.rglob('attempt-*.json')))}]}
        else:
            effective_config=dict(config)
            if contexts[eid].get('supplemental_attempt_limit'):
                effective_config['max_attempts']=contexts[eid]['supplemental_attempt_limit']
            if guard_path is not None:
                write(guard_path,{'impact_key':identity,'cache_directory':str(directory),'started_at':now(),
                    'prior_attempt_count':contexts[eid]['prior_attempt_count'],'max_new_attempts':effective_config['max_attempts']})
            value = grade_failed_evidence([row],context,packet,packet_dir,effective_config,directory,call=call)
            calls += value['api_calls']
        result = copy.deepcopy(value['results'][0])
        result['cache_directory'] = str(Path(value['reused_from']).parent if value.get('reused_from') else directory)
        results.append(result)
    bundle = {'contract_version':SEVERITY_VERSION,'status':'COMPLETE' if all(r['status']=='SCORED' for r in results) else 'PARTIAL',
        'results':results,'failed_evidence_count':len(results),'api_calls_this_invocation':calls,
        'reused_evidence_count':reused,'interrupted_evidence_ids':interrupted,
        'input_rows_sha256':fingerprint(rows),'contexts_sha256':fingerprint(contexts),'config_sha256':fingerprint(config)}
    return bundle


def finish_one(task, config, visual_path, *, call=None):
    if task.get('pending_identity_corrections'):
        return {'case_id':task['case_id'],'model_id':task['model_id'],'run_directory':task['run_directory'],
            'status':'WAITING_IDENTITY_CORRECTION','pending_identity_corrections':task['pending_identity_corrections'],
            'reason':'The parent report is preserved as history; explicit target correction invalidated dependent evidence.'}
    packet_cache={}
    loaded = _load_inputs(task,packet_cache)
    base = {'case_id':task['case_id'],'model_id':task['model_id'],'run_directory':task['run_directory']}
    if loaded is None: return {**base,'status':'WAITING_FUNCTIONAL_RESULT'}
    rows,contexts,dimensions,legacy,packet,packet_dir,subject,provenance = loaded
    output = Path(task['run_directory'])/'experimental_scores'
    cache = Path(task['case_directory'])/'evaluation_runtime/experiment_v1/experimental_severity_cache'
    def previous():
        previous_run=Path(task['run_directory']);seen={previous_run.resolve()}
        while (previous_run/'run_manifest.json').exists():
            parent=read(previous_run/'run_manifest.json').get('parent_run')
            if not parent:break
            previous_run=Path(parent).resolve()
            if previous_run in seen:raise ValueError('Cyclic functional provenance.')
            seen.add(previous_run)
            try:
                old=_load_inputs({**task,'run_directory':str(previous_run)},packet_cache)
                if old:yield old[0],old[1],old[4]
            except (ValueError,FileNotFoundError):pass  # Ineligible old sources never justify cache reuse.
    bundle = _cached_severity(rows,contexts,packet,packet_dir,config,cache,call=call,previous_inputs=previous)
    visual = _visual_for(task,visual_path)
    stable_bundle = {k:v for k,v in bundle.items() if k not in {'api_calls_this_invocation','reused_evidence_count'}}
    report = build_run_report(rows,stable_bundle,legacy['gates'],subject,dimensions,visual,legacy_result=legacy)
    report['source_provenance'] = provenance
    report['severity_api_config'] = config
    # Invocation counters are operational metadata, not a new score version.
    semantic = copy.deepcopy(report)
    identity = fingerprint(semantic)
    directory = output/'reports'/identity
    result_path = directory/'experiment_result.json'
    if not result_path.exists():
        write_run_report(report,directory)
        write(directory/'severity_results.json',stable_bundle)
    return {**base,'status':'PROCESSED','report_status':report['status'],'report_path':str(result_path),
        'severity_failed_count':bundle['failed_evidence_count'],
        'severity_scored_count':sum(r['status']=='SCORED' for r in bundle['results']),
        'api_calls_this_invocation':bundle['api_calls_this_invocation'],
        'severity_reused_count':bundle['reused_evidence_count'],
        'visual_available':visual is not None,'provenance':provenance}


def _watch_signature(task,config_path,visual_path):
    """Poll metadata for immutable completed inputs; revalidate fully on any change."""
    run=Path(task['run_directory']);manifest=run/'run_manifest.json'
    paths=[run/'score_result.json',manifest,Path(config_path),Path(visual_path)]
    base=Path(task['case_directory'])/'evaluation_runtime/experiment_v1'
    paths += [base/'severity_context_current.json',base/'severity_context_overrides.json']
    pointer=base/'severity_context_current.json'
    if pointer.exists():paths.append(Path(read(pointer)['path']))
    if manifest.exists():
        value=read(manifest)
        paths += [Path(p) for p in value.get('source_hashes',{})]
        for key in ('compiled_eval_rules','acquisition_plan','evidence_packet','evidence_package'):
            p=value.get(key)
            if isinstance(p,dict):p=p.get('path')
            if p:paths.append(Path(p))
        capture=value.get('capture_directory')
        if isinstance(capture,dict):capture=capture.get('path')
        if capture:
            paths += [Path(capture)/name for name in ('evidence_packet.json','evidence_package.json','collection-01/evidence_package.json')]
    records=[]
    for path in sorted(set(paths)):
        s=path.stat() if path.exists() else None
        records.append((str(path),s.st_size if s else None,s.st_mtime_ns if s else None))
    return fingerprint({'task':task,'files':records})


def finish_ready(manifest_path, config_path, visual_path, out, *, workers=4, call=None, plots=True,completed_cache=None):
    if type(workers) is not int or not 1 <= workers <= 4: raise ValueError('Use one to four severity workers.')
    tasks = load_tasks(manifest_path); config = read(config_path)
    # Severity uses compact failure facts, never the large functional Judge payload.
    config = {k:config[k] for k in ('enabled','model','accepted_response_models','provider','temperature','timeout_seconds','max_attempts') if k in config}
    config.update(max_output_tokens=1600,max_images=3,max_request_characters=60000)
    results = []; directory = Path(out); directory.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures={};signatures={}
        for task in tasks:
            key=(task['case_id'],task['model_id'])
            signature=_watch_signature(task,config_path,visual_path) if completed_cache is not None else None
            signatures[key]=signature
            cached=completed_cache.get(key) if completed_cache is not None else None
            if cached and cached['signature']==signature:
                result=copy.deepcopy(cached['result']);result['api_calls_this_invocation']=0
                results.append(result)
            else:futures[pool.submit(finish_one,task,config,visual_path,call=call)]=task
        for future in as_completed(futures):
            task = futures[future]
            try: result = future.result()
            except Exception as exc:
                result = {'case_id':task['case_id'],'model_id':task['model_id'],'status':'INPUT_OR_REPORT_ERROR',
                          'error':error_record(exc,local=True)}
            results.append(result)
            if completed_cache is not None and result['status']=='PROCESSED':
                key=(task['case_id'],task['model_id'])
                completed_cache[key]={'signature':signatures[key],'result':copy.deepcopy(result)}
            write(directory/'finish_progress.json',{'contract_version':VERSION,'updated_at':now(),'expected_count':len(tasks),'results':results})
    order = {(t['case_id'],t['model_id']):i for i,t in enumerate(tasks)}
    results.sort(key=lambda v:order[(v['case_id'],v['model_id'])])
    reports = [read(r['report_path']) for r in results if r['status']=='PROCESSED']
    summary_path = None
    if reports and plots:
        version = fingerprint([{'subject':r['subject'],'scores':r['scores'],'status':r['status'],
                               'source_provenance':r['source_provenance'],
                               'report_contract_version':r['contract_version'],
                               'mandatory_unresolved_counts':r.get('mandatory_unresolved_counts')} for r in reports])
        summary_dir = directory/'summaries'/version
        if not (summary_dir/'experiment_summary.json').exists(): write_experiment_summary(reports,summary_dir)
        summary_path = str(summary_dir/'experiment_summary.json')
    status = {'contract_version':VERSION,'updated_at':now(),'expected_count':len(tasks),
        'processed_count':len(reports),'complete_score_count':sum(r['status']=='COMPLETE_EXPERIMENTAL' for r in reports),
        'visual_count':sum(r.get('visual_available',False) for r in results),'results':results,'summary_path':summary_path,
        'api_calls_this_invocation':sum(r.get('api_calls_this_invocation',0) for r in results),
        'all_functional_results_processed':len(reports)==len(tasks),
        'boundary':'Experimental scores only. Partial/U and missing outputs are retained, never imputed or formally accepted.'}
    write(directory/'finish_status.json',status)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=HERE/'visual_manifest.json')
    parser.add_argument('--config',type=Path,default=HERE/'judge_config.json')
    parser.add_argument('--visual',type=Path,default=HERE/'visual_scores.json')
    parser.add_argument('--out',type=Path,default=HERE/'score_outputs')
    parser.add_argument('--workers',type=int,default=4)
    parser.add_argument('--all-ready',action='store_true',help='Process every currently ready run from the explicit manifest.')
    parser.add_argument('--watch',action='store_true',help='Continue polling until all cohort runs and visual entries are processed.')
    parser.add_argument('--poll-seconds',type=float,default=20)
    args = parser.parse_args()
    if not args.all_ready and not args.watch: parser.error('Select --all-ready or --watch explicitly.')
    if not 1 <= args.poll_seconds <= 60: parser.error('Polling interval must be 1..60 seconds.')
    completed_cache={}
    while True:
        status = finish_ready(args.manifest,args.config,args.visual,args.out,workers=args.workers,completed_cache=completed_cache)
        print(json.dumps({k:status[k] for k in ('expected_count','processed_count','complete_score_count','visual_count','api_calls_this_invocation','summary_path')},ensure_ascii=False),flush=True)
        if not args.watch or status['all_functional_results_processed'] and status['visual_count']==status['expected_count']: break
        time.sleep(args.poll_seconds)


if __name__ == '__main__': main()
