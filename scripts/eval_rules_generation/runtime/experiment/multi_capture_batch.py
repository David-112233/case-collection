"""Collect the fourteen prepared cases, with two isolated browser jobs at most."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from datetime import datetime,timezone
import argparse,json,traceback
from .multi_capture import collect
from ...preparation.multi_case.storage import save_json

ORDER=['120','116','153','141','142','159','105','109','070','135','137','149','190','115']
ROOT=Path(__file__).resolve().parents[4]

def main():
    p=argparse.ArgumentParser();p.add_argument('--cases',nargs='*',default=ORDER);p.add_argument('--models',nargs='*',default=['deepseek','qwen']);p.add_argument('--suffix',default='');p.add_argument('--judge-config',type=Path);p.add_argument('--workers',type=int,choices=[1,2],default=2);a=p.parse_args()
    jobs=[]
    for number in a.cases:
        case=next((ROOT/'cases').glob('case-'+number+'-*'))
        for model in a.models:
            jobs.append((case,model,case/'evaluation_runtime/experiment_v1'/(model+'_capture'+a.suffix)))
    results=[]
    summary=ROOT/'scripts/eval_rules_generation/runtime/experiment'/('multi_capture_batch'+a.suffix+'.json')
    def work(job):
        case,model,out=job
        if (out/'run_manifest.json').exists():
            existing=json.loads((out/'run_manifest.json').read_text('utf8'))
            if existing.get('status')=='COMPLETED':return {'case_id':case.name,'model':model,'directory':str(out),'status':'EXISTING_COMPLETED','counts':existing['result']['counts']}
            return {'case_id':case.name,'model':model,'directory':str(out),'status':'EXISTING_INCOMPLETE_REQUIRES_NEW_RUN'}
        try:
            subject=case/(case.name.rsplit('-',1)[0]+'-'+model+'.html')
            result=collect(case,subject,out,model,judge_config=a.judge_config)
            return {'case_id':case.name,'model':model,'directory':str(out),'status':result['status'],'counts':result['counts']}
        except Exception as exc:
            error={'case_id':case.name,'model':model,'directory':str(out),'status':'ERROR','error':str(exc),'traceback':traceback.format_exc()}
            out.mkdir(parents=True,exist_ok=True);save_json(out/'collection_error.json',error);return error
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(work,j) for j in jobs]
        for f in as_completed(futures):
            result=f.result();results.append(result)
            save_json(summary,{'at':datetime.now(timezone.utc).isoformat(),'completed':len(results),'total':len(jobs),'results':results})
            print('JOB_DONE '+json.dumps(result,ensure_ascii=False),flush=True)
    print('BATCH_DONE '+str(summary),flush=True)

if __name__=='__main__':main()
