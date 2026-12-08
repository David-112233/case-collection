"""Continue a preserved case-004 experimental capture with bounded program/API scoring."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,shutil,base64,io,json,hashlib
from ..common import read,write,sha,now,error_record,fingerprint
from ..api_judge import judge,apply_judge,BudgetedClient,unresolved
from ..deterministic_evaluator import evaluate
from ..causal_bindings import bind
from ..dependency_branches import adapt
from ..aggregate_scores import aggregate
from ...preparation.multi_case.compat import isolated
from .. import api_judge as api_module

def original_frame_envelope(*args,**kwargs):
    envelope=api_module.prepare_envelope(*args,**kwargs)
    # These contexts are literal crops from an already included viewport frame.
    # Remove redundant presentation copies, not any observation/member/state.
    from PIL import Image
    directory=Path(args[3] if len(args)>3 else kwargs['directory'])
    viewports={a['sample_id']:a for a in envelope['assets'] if a['kind']=='viewport'}
    dropped=[]
    for a in envelope['assets']:
        if a['kind']!='target_context':continue
        source=viewports.get(a['sample_id']);box=a.get('pixel_box_viewport')
        if source is None or box is None:continue
        with Image.open(directory/source['path']) as full,Image.open(directory/a['path']) as crop:
            same=full.crop(box).convert('RGBA');actual=crop.convert('RGBA')
            if same.size==actual.size and same.tobytes()==actual.tobytes():dropped.append(a['asset_id'])
    envelope['assets']=[a for a in envelope['assets'] if a['asset_id'] not in dropped]
    keep={a['asset_id'] for a in envelope['assets']}
    for sample in envelope['samples']:
        sample['asset_ids']=[a for a in sample['asset_ids'] if a in keep]
        if not sample['asset_ids']:raise ValueError('Original-frame presentation would lose a sample image')
    envelope['presentation_policy']={'mode':'original_frames_only','omitted_same_frame_crop_ids':dropped,'boundary':'All observations, native frames, document images, members and states retained.'}
    return envelope

class ReuseValidatedCalls:
    """Reuse byte-identical prior prompts on the same immutable capture only."""
    def __init__(self,config,parent=None,out=None):
        self.client=BudgetedClient(config);self.cache={};self.reused=[];self.config=config;self.out=out
        if parent:
            for path in (Path(parent)/'judge').rglob('attempt-*.json'):
                row=read(path)
                reusable=row.get('validation')=='PASS' and row.get('model') in config['accepted_response_models']
                if reusable and config.get('presentation_enlargement'):
                    answer=json.loads(row['content']);reusable=answer.get('verdict') in {'PASS','FAIL'} and not answer.get('independent_unresolved')
                if reusable:
                    self.cache[row['prompt_sha256']]=(path,row)
    @property
    def calls(self):return self.client.calls
    def __call__(self,prompt,images):
        cached=self.cache.get(fingerprint(prompt))
        if cached:
            path,row=cached;self.reused.append(str(path))
            return {**{k:row.get(k) for k in ('content','model','usage','request_id','finish_reason')},'reused_validated_response':str(path)}
        # JSON mode alone did not prevent unescaped quoted page text in actual replies.
        intro='Return valid JSON. Inside JSON string values, use single quotes for quoted page text, or escape embedded double quotes correctly. Do not repair evidence or change the criterion.\n'
        views=[];sent_images=list(images)
        if self.config.get('presentation_enlargement'):
            from PIL import Image
            for index,url in enumerate(images):
                raw=base64.b64decode(url.split(',',1)[1])
                with Image.open(io.BytesIO(raw)) as original:
                    # Only display magnification of small existing contexts, not a new render.
                    factor=4 if max(original.size)<=512 else 2 if max(original.size)<=1024 else 1
                    if factor==1:continue
                    enlarged=original.resize((original.width*factor,original.height*factor),Image.Resampling.NEAREST)
                    buffer=io.BytesIO();enlarged.save(buffer,format='PNG');derived=buffer.getvalue()
                    identity=hashlib.sha256(derived).hexdigest();path=self.out/'presentation_views'/(identity+'.png');path.parent.mkdir(parents=True,exist_ok=True)
                    if not path.exists():path.write_bytes(derived)
                    sent_images[index]='data:image/png;base64,'+base64.b64encode(derived).decode()
                    views.append({'image_number':index+1,'original_sha256':hashlib.sha256(raw).hexdigest(),'original_size':list(original.size),'display_scale':factor,'derived_sha256':identity,'path':str(path)})
            intro+='Small context images are enlarged with nearest-neighbor pixel replication solely for legibility. Original CSS pixel dimensions and observations remain authoritative; enlargement is not another state or new measurement. Never infer a failure merely because an edge remains unclear. Presentation lineage: '+json.dumps(views)+'\n'
        sent_prompt=intro+prompt;response=self.client(sent_prompt,sent_images)
        return {**{k:getattr(response,k,None) for k in ('content','model','usage','request_id','finish_reason')},'actual_wire_prompt_sha256':fingerprint(sent_prompt),'presentation_views':views}

def run(case,capture,out,workers=4,config_path=None,resume_from=None,magnify_contexts=False,original_frames_only=False,evidence_ids=None):
    case=Path(case).resolve();capture=Path(capture).resolve();out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    prep=case/'evaluation_preparation/v1';runtime=case/'evaluation_runtime'
    packet_dir=capture/'collection-01';packet=read(packet_dir/'evidence_package.json')
    plan=read(prep/'acquisition_plan.json');compiled=read(prep/'compiled_eval_rules.json')
    subject=read(capture/'subject_manifest.json');gates=read(capture/'gate_results.json')
    assert subject['output_sha256']==packet['subject']['output_sha256']==sha(capture/'original.html')
    config_path=Path(config_path).resolve() if config_path else runtime/'judge_config.json'
    config={**read(config_path),'partition_plan':read(runtime/'judge_partition_plan.json')}
    if magnify_contexts:config['presentation_enlargement']=4
    if original_frames_only:config['presentation_policy']='original_frames_only'
    assert config['enabled'] and config['max_attempts']==4
    sources={str(p):sha(p) for p in [prep/'acquisition_plan.json',prep/'compiled_eval_rules.json',packet_dir/'evidence_package.json',config_path,runtime/'judge_partition_plan.json']}
    manifest={'state':'RUNNING','started_at':now(),'subject':subject,'capture_directory':str(packet_dir),
      'compiled_eval_rules':str(prep/'compiled_eval_rules.json'),'acquisition_plan':str(prep/'acquisition_plan.json'),
      'source_hashes':sources,'experiment_mode':'DEC-030','formal_score':None}
    write(out/'run_manifest.json',manifest);write(out/'subject_manifest.json',subject);write(out/'gate_results.json',gates);write(out/'effective_judge_config.json',config)
    rows=evaluate(compiled,plan,packet);write(out/'deterministic_verdicts.json',rows)
    if resume_from:
        resume_from=Path(resume_from).resolve();previous=read(resume_from/'run_manifest.json')
        if previous['state']!='COMPLETED' or previous['subject']!=subject:raise ValueError('Only a completed same-subject run can be resumed')
        for p in [prep/'acquisition_plan.json',prep/'compiled_eval_rules.json',packet_dir/'evidence_package.json',runtime/'judge_partition_plan.json']:
            if previous['source_hashes'].get(str(p))!=sha(p):raise ValueError('Previous evaluation facts or declarations changed')
        if read(resume_from/'deterministic_verdicts.json')!=rows:raise ValueError('Deterministic execution changed; explicit reevaluation required')
        prior_config=read(resume_from/'effective_judge_config.json')
        for key in ('model','provider','temperature','partition_plan'):
            if config.get(key)!=prior_config.get(key):raise ValueError('Cannot reuse answers across changed Judge identity/protocol')
        rows=read(resume_from/'evidence_verdicts.json')
        manifest['parent_run']=str(resume_from);manifest['resumption_scope']='Retry unresolved Judge conditions only; preserve previous confirmed conditions and exact-prompt validated responses.'
        write(out/'run_manifest.json',manifest)
    client=ReuseValidatedCalls(config,resume_from,out)
    selected=[(i,r) for i,r in enumerate(rows) if r.get('judge_required') and (not resume_from or r['verdict']=='UNRESOLVED' or r.get('judge_result',{}).get('verdict')=='UNRESOLVED' or r.get('judge_result',{}).get('independent_unresolved'))]
    if evidence_ids:
        if not set(evidence_ids)<={r['evidence_id'] for r in rows}:raise ValueError('Unknown selected Evidence')
        selected=[(i,r) for i,r in selected if r['evidence_id'] in evidence_ids]
    judge_fn=isolated(judge,prepare_envelope=original_frame_envelope) if original_frames_only else judge
    completed=0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks={pool.submit(judge_fn,plan,packet,r['evidence_id'],packet_dir,out/'judge'/r['evidence_id'],config,client):(i,r) for i,r in selected}
        for future in as_completed(tasks):
            i,row=tasks[future]
            try:answer=future.result()
            except Exception as exc:
                answer=unresolved(row['evidence_id'],'Evaluator request failed');answer['error']=error_record(exc,local=isinstance(exc,ValueError));write(out/'judge_errors'/f"{row['evidence_id']}.json",answer)
            rows[i]=apply_judge(row,answer)
            completed+=1
            write(out/'progress.json',{'completed':completed,'planned':len(selected),'api_attempts':client.calls,'reused_calls':len(client.reused),'last_evidence':row['evidence_id'],'last_verdict':rows[i]['verdict']})
            print(subject['model_id'],row['evidence_id'],rows[i]['verdict'],flush=True)
    branches=adapt(compiled,plan,packet,rows,read(runtime/'dependency_plan.json'));rows=branches['condition_rows']
    dependencies=bind(compiled,plan,packet,rows,read(runtime/'dependency_plan.json'))
    dependencies['dependencies']=branches['dependencies']+dependencies['dependencies'];dependencies['audit']=branches['audit']+dependencies['audit']
    changed=[p for p,h in sources.items() if sha(p)!=h]
    if changed:raise ValueError('Experiment sources changed while scoring: '+str(changed))
    result=aggregate(compiled,rows,gates,publication={'enabled':False,'release_ready':False,'subject_kind':'model_output','identity_valid':True,'environment_valid':packet['environment_check']['status']=='PASS','subject_sha256':subject['output_sha256']},dependencies=dependencies['dependencies'])
    result['experiment_mode']='DEC-030';result['formal_score']=None
    write(out/'dependency_bindings.json',dependencies);write(out/'evidence_verdicts.json',rows);write(out/'requirement_results.json',result['requirements']);write(out/'attribution.json',result['attribution'])
    manifest.update(state='COMPLETED',finished_at=now(),api_attempts=client.calls,reused_calls=client.reused);write(out/'run_manifest.json',manifest)
    write(out/'score_result.json',result)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    p.add_argument('--config',type=Path);p.add_argument('--resume-from',type=Path)
    p.add_argument('--magnify-contexts',action='store_true')
    p.add_argument('--original-frames-only',action='store_true');p.add_argument('--evidence-ids',nargs='+')
    a=p.parse_args();run(a.case,a.capture,a.out,a.workers,a.config,a.resume_from,a.magnify_contexts,a.original_frames_only,a.evidence_ids)
