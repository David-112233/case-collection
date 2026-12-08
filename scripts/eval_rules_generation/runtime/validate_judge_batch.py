"""Preparation-only GT/fixture API rehearsal, with independent per-Evidence logs."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from .common import HERE,read,write,new_directory,sha,now,fingerprint,error_record
from .api_judge import judge,apply_judge,BudgetedClient,unresolved
from .deterministic_evaluator import evaluate
from .aggregate_scores import aggregate
from .causal_bindings import bind
from .dependency_branches import adapt

def run(preparation,packet_directory,runtime,out,evidence_ids=None,workers=2):
    out=new_directory(out)
    plan=read(preparation/'acquisition_plan.json');compiled=read(preparation/'compiled_eval_rules.json')
    packet=read(packet_directory/'evidence_package.json')
    if packet['subject']['subject_kind']!='gt_diagnostic':
        raise ValueError('preparation API rehearsal cannot process a model output')
    config={**read(runtime/'judge_config.json'),'partition_plan':read(runtime/'judge_partition_plan.json'),'enabled':True,'status':'DIAGNOSTIC_ONLY'}
    rows=evaluate(compiled,plan,packet)
    selected=[r for r in rows if r.get('judge_required') and (evidence_ids is None or r['evidence_id'] in evidence_ids)]
    if len(selected)*config['max_attempts']>config['max_calls_per_run']:raise ValueError('batch exceeds fixed API call limit')
    source_paths=[p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.py','.js','.json','.txt'}]
    source_paths += [runtime/n for n in ('judge_config.json','judge_partition_plan.json','dependency_plan.json')]
    source_paths += [preparation/'compiled_eval_rules.json',preparation/'acquisition_plan.json',packet_directory/'evidence_package.json']
    source_hashes={str(p):sha(p) for p in source_paths}
    manifest={'status':'RUNNING','started_at':now(),'subject':packet['subject'],
        'packet_sha256':sha(packet_directory/'evidence_package.json'),'config':config,'config_sha256':fingerprint(config),
        'source_hashes':source_hashes,
        'selected_evidence_ids':[r['evidence_id'] for r in selected],
        'scientific_boundary':'GT/fixture diagnostic; no human agreement or acceptance inferred'}
    write(out/'batch_manifest.json',manifest)
    results={}
    client=BudgetedClient(config)
    with ThreadPoolExecutor(max_workers=max(1,min(workers,2))) as pool:
        futures={pool.submit(judge,plan,packet,r['evidence_id'],packet_directory,out/'judge'/r['evidence_id'],config,client):r['evidence_id'] for r in selected}
        for future in as_completed(futures):
            evidence_id=futures[future]
            try:
                results[evidence_id]=future.result()
            except Exception as exc:
                results[evidence_id]=unresolved(evidence_id,'Evaluator could not prepare or validate this API request')
                results[evidence_id]['error']=error_record(exc,local=True)
                write(out/'judge_errors'/f'{evidence_id}.json',results[evidence_id])
            print(evidence_id,results[evidence_id]['verdict'],flush=True)
    for i,row in enumerate(rows):
        if row['evidence_id'] in results:rows[i]=apply_judge(row,results[row['evidence_id']])
    dependency_plan=read(runtime/'dependency_plan.json')
    branches=adapt(compiled,plan,packet,rows,dependency_plan)
    rows=branches['condition_rows']
    dependencies=bind(compiled,plan,packet,rows,dependency_plan)
    dependencies['dependencies']=branches['dependencies']+dependencies['dependencies']
    dependencies['audit']=branches['audit']+dependencies['audit']
    dependencies['judge_branches']=branches['judge_branches']
    score=aggregate(compiled,rows,[],publication={'enabled':False,'release_ready':False,'subject_kind':'gt_diagnostic'},dependencies=dependencies['dependencies'])
    write(out/'evidence_verdicts.json',rows);write(out/'dependency_bindings.json',dependencies);write(out/'score_result.json',score)
    usage=[]
    for path in sorted((out/'judge').rglob('attempt-*.json')):
        record=read(path)
        usage.append({'path':str(path.relative_to(out)),'request_id':record.get('request_id'),
                      'model':record.get('model'),'usage':record.get('usage'), 'validation':record.get('validation')})
    changed=[p for p,h in source_hashes.items() if not Path(p).exists() or sha(Path(p))!=h]
    summary={'status':'INVALIDATED_SOURCE_CHANGE' if changed else 'COMPLETED','changed_sources':changed,
             'counts':{v:sum(r['verdict']==v for r in rows) for v in ('PASS','FAIL','UNRESOLVED')},
             'judge_requests':len(selected),'calls':usage,'formal_score':None,'human_agreement':'NOT_TESTED',
             'note':'Gates not rerun here; full formal route is evaluate.py. API verdicts are not human acceptance.'}
    write(out/'summary.json',summary)
    manifest.update(status=summary['status'],finished_at=now(),actual_api_calls=client.calls,changed_sources=changed)
    write(out/'batch_manifest.json',manifest)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--preparation',type=Path,required=True);p.add_argument('--packet-directory',type=Path,required=True)
    p.add_argument('--runtime',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--evidence',action='append');p.add_argument('--workers',type=int,default=2)
    a=p.parse_args();run(a.preparation,a.packet_directory,a.runtime,a.out,a.evidence,a.workers)
