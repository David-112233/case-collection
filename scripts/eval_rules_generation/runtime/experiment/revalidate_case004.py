"""Replay preserved API replies after a coverage-validator correction; no API."""
import argparse,json
from pathlib import Path
from ..common import read,write,sha,now,fingerprint
from ..api_judge import validate_answer,apply_judge,prepare_envelope,portable_request
from ..judge_partitions import merge_answers
from ..aggregate_scores import aggregate
from ..dependency_branches import adapt
from ..causal_bindings import bind

def run(case,parent,out,sources,part_overrides=None):
    case,parent,out=map(lambda p:Path(p).resolve(),(case,parent,out))
    manifest=read(parent/'run_manifest.json');prep=case/'evaluation_preparation/v1'
    if manifest['state']!='COMPLETED':raise ValueError('Parent must be completed')
    for path,value in manifest['source_hashes'].items():
        if sha(path)!=value:raise ValueError('Parent source changed')
    compiled=read(prep/'compiled_eval_rules.json');plan=read(prep/'acquisition_plan.json')
    directory=Path(manifest['capture_directory']);packet=read(directory/'evidence_package.json')
    if packet['subject']['output_sha256']!=manifest['subject']['output_sha256']:raise ValueError('Subject mismatch')
    rows=read(parent/'evidence_verdicts.json');gates=read(parent/'gate_results.json')
    if out.exists() and any(out.iterdir()):raise ValueError('Output must be absent or empty')
    out.mkdir(parents=True,exist_ok=True)
    audit=[]
    for eid,source in sources.items():
        row=next(r for r in rows if r['evidence_id']==eid)
        envelope=portable_request(prepare_envelope(plan,packet,eid,directory,read(parent/'effective_judge_config.json')))
        parts=[];answers=[]
        for part_dir in sorted(source.glob('part-*')):
            original_part=part_dir
            part_dir=(part_overrides or {}).get(eid+':'+part_dir.name,part_dir)
            request=read(part_dir/'request.json')
            if part_dir!=original_part:
                original_request=read(original_part/'request.json')
                for key in ('subject','evidence_id','criterion','required_states','partition'):
                    if request.get(key)!=original_request.get(key):raise ValueError('Partition supplement changed responsibility: '+key)
            if request['evidence_id']!=eid or request['subject']!=envelope['subject'] or request['criterion']!=envelope['criterion']:raise ValueError('Preserved API request identity mismatch')
            answer=None;attempts=[]
            config=read(part_dir/'call_identity.json')['config'] if (part_dir/'call_identity.json').exists() else {}
            for path in sorted(part_dir.glob('attempt-*.json'),reverse=True):
                raw=read(path)
                try:
                    if raw.get('model') not in config.get('accepted_response_models',[]) or raw.get('finish_reason') not in (None,'stop'):raise ValueError('Wrong model or incomplete response')
                    answer=validate_answer(json.loads(raw['content']),request)
                    attempts.append({'path':str(path.resolve()),'sha256':sha(path),'revalidated':'PASS'});break
                except (ValueError,KeyError,TypeError) as exc:attempts.append({'path':str(path.resolve()),'sha256':sha(path),'revalidated':'UNRESOLVED','reason':str(exc)})
            if answer is None:answer=read(part_dir/'result.json')
            parts.append(request);answers.append(answer)
            audit.append({'evidence_id':eid,'request':str((part_dir/'request.json').resolve()),'request_sha256':sha(part_dir/'request.json'),'attempts':attempts})
        answer=merge_answers(envelope,parts,answers)
        if row['verdict']=='FAIL' and answer['verdict']!='FAIL':raise ValueError('Coverage repair cannot erase a confirmed failure')
        rows[rows.index(row)]=apply_judge(row,answer)
        write(out/'revalidated'/f'{eid}.json',answer)
    dep_plan=read(case/'evaluation_runtime/dependency_plan.json')
    branches=adapt(compiled,plan,packet,rows,dep_plan);rows=branches['condition_rows'];deps=bind(compiled,plan,packet,rows,dep_plan)
    deps['dependencies']=branches['dependencies']+deps['dependencies'];deps['audit']=branches['audit']+deps['audit']
    score=aggregate(compiled,rows,gates,publication={'enabled':False,'subject_kind':'model_output','identity_valid':True,
        'environment_valid':packet['environment_check']['status']=='PASS','subject_sha256':manifest['subject']['output_sha256']},dependencies=deps['dependencies'])
    score.update(experiment_mode='DEC-030',formal_score=None,formal_final_score=None)
    if score['validation_errors']:raise ValueError(score['validation_errors'])
    for name in ('deterministic_verdicts.json','effective_judge_config.json','subject_manifest.json'):
        write(out/name,read(parent/name))
    for name,value in [('evidence_verdicts.json',rows),('gate_results.json',gates),('requirement_results.json',score['requirements']),('attribution.json',score['attribution']),('dependency_bindings.json',deps),('revalidation_audit.json',audit)]:write(out/name,value)
    write(out/'run_manifest.json',{**manifest,'parent_run':str(parent),'state':'COMPLETED','finished_at':now(),
        'api_attempts':0,'revalidation_audit':str((out/'revalidation_audit.json').resolve()),
        'revalidation_code_sha256':sha(Path(__file__).parents[1]/'judge_revalidation.py')})
    write(out/'score_result.json',score)
    return {r['evidence_id']:{'verdict':r['verdict'],'gaps':len(r['unresolved_details'])} for req in score['requirements'] for r in req['conditions'] if r['evidence_id'] in sources}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('case','parent','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--source',action='append',required=True,help='Evidence ID=preserved Judge directory')
    p.add_argument('--part-source',action='append',default=[],help='Evidence ID:part-NNN=supplement directory; other partitions retained')
    a=p.parse_args();sources={eid:Path(path).resolve() for eid,path in (x.split('=',1) for x in a.source)}
    overrides={key:Path(path).resolve() for key,path in (x.split('=',1) for x in a.part_source)}
    print(json.dumps(run(a.case,a.parent,a.out,sources,overrides),ensure_ascii=False))
