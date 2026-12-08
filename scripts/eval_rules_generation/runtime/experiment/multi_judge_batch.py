"""Watch completed capture packages and run the authorized 28-output experiment."""
from __future__ import annotations
import argparse
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .multi_judge import run
from ..common import ROOT,read,write,now,error_record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--watch',action='store_true')
    parser.add_argument('--cases',nargs='+')
    parser.add_argument('--case-workers',type=int,default=2)
    parser.add_argument('--judge-workers',type=int,default=2)
    parser.add_argument('--status',type=Path)
    args=parser.parse_args();config=read(args.config)
    cases=args.cases or ['116','153','141','120','142','159','115','190','105','109','070','135','137','149']
    history=[];active={};attempted=set()
    status_path=args.status or Path(__file__).with_name('multi_judge_batch.json')
    with ThreadPoolExecutor(max_workers=args.case_workers) as pool:
        while True:
            for key,future in list(active.items()):
                if not future.done():continue
                try:
                    result=future.result();history.append({'case':key[0],'model':key[1],'status':result['experiment_status'],'unresolved':len(result['unresolved'])})
                except Exception as exc:history.append({'case':key[0],'model':key[1],'status':'ERROR','error':error_record(exc,local=True)})
                del active[key]
            completed=0;pending=[]
            for number in cases:
                case=next((ROOT/'cases').glob('case-'+number+'-*'));base=case/'evaluation_runtime/experiment_v1'
                for model in ('deepseek','qwen'):
                    key=(number,model);out=base/(model+'_judged')
                    if (out/'score_result.json').exists():completed+=1;continue
                    if out.exists() or key in active or key in attempted:continue
                    candidates=[p for p in base.glob(model+'_capture*') if (p/'evidence_packet.json').exists()]
                    if not candidates:continue
                    capture=max(candidates,key=lambda p:(p/'evidence_packet.json').stat().st_mtime)
                    # A replacement drawing action was explicitly queued; do
                    # not race it with the known invalid initial member path.
                    if number=='116' and model=='qwen' and capture.name=='qwen_capture':continue
                    pending.append((key,case,capture,out))
            for key,case,capture,out in pending:
                if len(active)>=args.case_workers:break
                attempted.add(key);active[key]=pool.submit(run,case,capture,out,config,args.judge_workers)
                print('START',key,capture.name,flush=True)
            write(status_path,{'at':now(),'completed_scores':completed,'total':len(cases)*2,'active':[list(k) for k in active],'history':history})
            if completed==len(cases)*2 or not args.watch and not active:break
            time.sleep(10)


if __name__=='__main__':main()
