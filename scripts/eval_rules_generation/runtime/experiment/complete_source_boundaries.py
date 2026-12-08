"""Revisit actual U replies that mistook an explicit attribution note for a test."""
from __future__ import annotations
import argparse,copy,re
from pathlib import Path
from ..common import read,write,sha,new_directory,now,fingerprint
from ..api_judge import BudgetedClient
from ..aggregate_scores import aggregate
from .multi_judge import call_judge,apply_result
from .repair_multi_run import original_judge_directory,replay_images


def needs_boundary_completion(condition,row):
    result=row.get('judge_result',{})
    if result.get('verdict')!='UNRESOLVED':return False
    # This finite rule recognizes explicit authored ownership notes. It never
    # splits source conditions, redefines Evidence, or supplies a target verdict.
    owners=re.findall(r'(?:由|交由)\s*(SR-\d+)\s*判定',condition['source_check'])
    if not owners:return False
    diagnosis=str(result.get('reason',''))+' '+str(result.get('independent_unresolved',[]))
    return any(owner in diagnosis for owner in owners)


def complete(parent,out,config):
    parent=Path(parent).resolve();manifest=read(parent/'run_manifest.json');capture=Path(manifest['capture_directory'])
    compiled_path=Path(manifest.get('compiled_eval_rules',manifest.get('compiled_path')));compiled=read(compiled_path)
    packet_path=capture/'evidence_packet.json';packet=read(packet_path);compiled_hash=sha(compiled_path)
    if sha(packet_path)!=manifest['packet_sha256']:raise ValueError('Original packet changed')
    rows=read(parent/'evidence_verdicts.json');conditions={r['id']+'.'+c['id']:c for r in compiled['requirements'] for c in r['conditions']}
    out=new_directory(out);current={**copy.deepcopy(manifest),'state':'RUNNING','parent_run':str(parent),
        'parent_score_sha256':sha(parent/'score_result.json'),'started_at':now(),
        'revision_scope':'Correct U-only confusion of explicit source attribution boundary; original facts/conditions preserved; aggregate accepts actual absent dimension'}
    write(out/'run_manifest.json',current);client=BudgetedClient(config);actions=[]
    for i,row in enumerate(rows):
        if not needs_boundary_completion(conditions[row['evidence_id']],row):continue
        directory=original_judge_directory(parent,row['evidence_id'])
        if directory is None:continue
        parts=sorted(directory.glob('part-*'))
        if len(parts)!=1 or not (parts[0]/'request.json').exists():
            actions.append({'evidence_id':row['evidence_id'],'action':'UNRESOLVED: finite correction supports original single-window request only'});continue
        request=read(parts[0]/'request.json');folder=out/'judge'/row['evidence_id']
        result=call_judge(request,replay_images(request,packet),capture,folder/'part-001',config,client)
        write(folder/'result.json',result)
        write(folder/'replay_manifest.json',{'original_request':str((parts[0]/'request.json').resolve()),'original_request_sha256':fingerprint(request),
            'change':'Prompt clarifies original attribution ownership; request data unchanged'})
        rows[i]=apply_result(row,result);actions.append({'evidence_id':row['evidence_id'],'action':'ORIGINAL_BOUNDARY_CLARIFIED','verdict':result['verdict']})
    gates=read(parent/'gate_results.json');score=aggregate(compiled,rows,gates,publication={'enabled':False,
        'subject_kind':packet['subject']['subject_kind'],'subject_sha256':packet['subject']['output_sha256'],
        'identity_valid':True,'environment_valid':packet['environment_check']['status']=='PASS'})
    score.update(experiment_mode='DEC-030',experiment_status='INCOMPLETE' if score['unresolved'] or score['validation_errors'] else 'COMPLETE',formal_score=None,formal_final_score=None)
    if (sha(packet_path)!=manifest['packet_sha256'] or sha(compiled_path)!=compiled_hash
            or sha(capture/'original.html')!=packet['subject']['output_sha256']):
        raise ValueError('Original source changed during boundary correction')
    write(out/'revision_actions.json',actions);write(out/'evidence_verdicts.json',rows);write(out/'gate_results.json',gates)
    write(out/'requirement_results.json',score['requirements']);write(out/'attribution.json',score['attribution'])
    current.update(state='COMPLETED',finished_at=now(),revision_api_calls=client.calls)
    write(out/'run_manifest.json',current);write(out/'score_result.json',score);return score


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','out','config'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();result=complete(a.parent,a.out,read(a.config));print('SOURCE_BOUNDARY_COMPLETED',len(result['unresolved']),flush=True)
