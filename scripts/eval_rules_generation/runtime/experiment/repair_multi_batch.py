"""Watch real static supplements and append one explicit judgment successor."""
from __future__ import annotations
import argparse
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..common import ROOT,read,write,now,error_record
from .finish_scores import _effective_run
from .repair_multi_run import repair
from .large_packet import read_packet


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--watch',action='store_true');a=p.parse_args()
    config=read(a.config);active={};attempted=set();history=[]
    numbers=['120','116','153','141','142','159','115','190','105','109','070','135','137','149']
    status_path=Path(__file__).with_name('repair_multi_batch.json');stable_cache={}
    with ThreadPoolExecutor(max_workers=2) as pool:
        while True:
            handoff_path=Path(__file__).with_name('multi_capture_handoff.json')
            handed={(r['case_id'],r['model']):Path(r['capture_directory']) for r in read(handoff_path)['results']} if handoff_path.exists() else {}
            for key,future in list(active.items()):
                if not future.done():continue
                try:
                    result=future.result();history.append({'case':key[0],'model':key[1],'status':result['experiment_status'],'unresolved':len(result['unresolved'])})
                except Exception as exc:history.append({'case':key[0],'model':key[1],'status':'ERROR','error':error_record(exc,local=True)})
                del active[key]
            completed=0
            for number in numbers:
                case=next((ROOT/'cases').glob('case-'+number+'-*'));base=case/'evaluation_runtime/experiment_v1'
                for model in ('deepseek','qwen'):
                    key=(number,model);initial=base/(model+'_judged');out=base/(model+'_judged_repaired01')
                    if (out/'score_result.json').exists():completed+=1;continue
                    if key in active or key in attempted or out.exists() or len(active)>=2:continue
                    if not (initial/'score_result.json').exists():continue
                    # The original batch predated case Gates. Wait for its
                    # already-scheduled Gate successor so the chain stays linear.
                    if not (initial/'case_gate_adaptation.json').exists() and not (base/(model+'_judged_02')/'score_result.json').exists():continue
                    if number=='116' and model=='deepseek' and not (base/'deepseek_judged_03/score_result.json').exists():continue
                    if number=='116' and model=='deepseek' and (base/'deepseek_judged_capacity04').exists() and not (base/'deepseek_judged_capacity04/score_result.json').exists():continue
                    if number=='116' and model=='deepseek' and not (base/'deepseek_capture_stable02/evidence_packet.json').exists():continue
                    parent=_effective_run(initial)
                    candidates=[c for c in [handed.get((case.name,model)),base/(model+'_capture_stable02'),base/(model+'_capture_stable01'),base/(model+'_capture_rootstatic01')] if c is not None]
                    capture=next((c for c in candidates if (c/'evidence_packet.json').exists()),None)
                    if capture is None:
                        current=Path(read(parent/'run_manifest.json')['capture_directory']);packet_path=current/'evidence_packet.json'
                        identity=(str(packet_path),packet_path.stat().st_mtime)
                        if identity not in stable_cache:
                            packet=read_packet(packet_path)
                            records=[s for s in packet['samples'] if 'static_initial_no_hover_no_focus' in s['state_templates']]
                            stable_cache[identity]=bool(records) and all(s.get('stability',{}).get('status')=='PASS' for s in records)
                        if not stable_cache[identity]:continue
                        capture=current
                    attempted.add(key);active[key]=pool.submit(repair,case,parent,capture,out,config,2)
                    print('REPAIR_START',number,model,parent.name,flush=True)
            write(status_path,{'at':now(),'completed':completed,'total':28,'active':[list(k) for k in active],'history':history})
            if completed==28 or not a.watch and not active:break
            time.sleep(10)


if __name__=='__main__':main()
