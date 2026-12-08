"""Run explicitly selected static supplements with two browser jobs at most."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import argparse,json,traceback
from .supplement_static import supplement
from ...preparation.policy import read_json
from ...preparation.multi_case.storage import save_json

def main():
    p=argparse.ArgumentParser();p.add_argument('--jobs',type=Path,required=True);p.add_argument('--index',type=Path,required=True);p.add_argument('--workers',type=int,choices=[1,2],default=2);a=p.parse_args()
    jobs=read_json(a.jobs);results=[]
    def work(job):
        case=Path(job['case']);base=Path(job['base']);model=job['model']
        patch=case/'evaluation_runtime/experiment_v1'/(model+'_capture_static01')
        out=case/'evaluation_runtime/experiment_v1'/(model+'_capture_stable01')
        try:
            result=supplement(case,base,patch,out)
            return {'case_id':case.name,'model':model,'base':str(base.resolve()),'patch':str(patch.resolve()),'merged':str(out.resolve()),'status':'COMPLETED','summary':result}
        except Exception as exc:
            row={'case_id':case.name,'model':model,'base':str(base.resolve()),'patch':str(patch.resolve()),'merged':str(out.resolve()),'status':'ERROR','error':str(exc),'traceback':traceback.format_exc()}
            return row
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(work,j) for j in jobs]
        for future in as_completed(futures):
            row=future.result();results.append(row);save_json(a.index,{'completed':len(results),'total':len(jobs),'results':results})
            print('STATIC_DONE '+json.dumps(row,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
