"""Add only the missing case Gate route to completed exploratory judgments."""
from __future__ import annotations
import argparse
import copy
import time
from pathlib import Path
from ..common import ROOT,read,write,sha,new_directory,now
from ..aggregate_scores import aggregate
from .case_gates import judge_case_gates


def finalize(case,parent,out,config):
    case,parent,out=Path(case),Path(parent),new_directory(out)
    manifest=read(parent/'run_manifest.json')
    capture=Path(manifest['capture_directory'])
    compiled_path=Path(manifest.get('compiled_eval_rules',manifest.get('compiled_path',case/'evaluation_preparation/v1/compiled_eval_rules.json')))
    plan_path=Path(manifest.get('acquisition_plan',manifest.get('plan_path',case/'evaluation_preparation/v1/acquisition_plan.json')))
    packet_path=capture/'evidence_packet.json';packet=read(packet_path);compiled=read(compiled_path)
    if sha(packet_path)!=manifest['packet_sha256'] or sha(plan_path)!=packet['plan_sha256']:raise ValueError('Parent packet/plan source changed')
    if sha(capture/'original.html')!=packet['subject']['output_sha256']:raise ValueError('Parent subject changed')
    rows=read(parent/'evidence_verdicts.json');gates=read(parent/'gate_results.json')
    current={**copy.deepcopy(manifest),'state':'RUNNING','parent_run':str(parent.resolve()),
        'parent_score_sha256':sha(parent/'score_result.json'),'compiled_eval_rules':str(compiled_path),
        'acquisition_plan':str(plan_path),'started_at':now(),'revision_scope':'case Gates and factual attribution only; successful Evidence/API decisions reused unchanged'}
    write(out/'run_manifest.json',current)
    result=judge_case_gates(compiled,rows,gates,packet,capture,config,out/'case_gates')
    write(out/'case_gate_adaptation.json',result)
    rows,gates=result['condition_rows'],result['gates']
    score=aggregate(compiled,rows,gates,publication={'enabled':False,'subject_kind':packet['subject']['subject_kind'],
        'subject_sha256':packet['subject']['output_sha256'],'identity_valid':True,'environment_valid':packet['environment_check']['status']=='PASS'})
    score.update(experiment_mode='DEC-030',experiment_status='INCOMPLETE' if score['unresolved'] or score['validation_errors'] else 'COMPLETE',formal_score=None,formal_final_score=None)
    write(out/'evidence_verdicts.json',rows);write(out/'gate_results.json',gates)
    write(out/'requirement_results.json',score['requirements']);write(out/'attribution.json',score['attribution'])
    current.update(state='COMPLETED',finished_at=now(),revision_api_calls=result['api_calls'])
    write(out/'run_manifest.json',current);write(out/'score_result.json',score)
    return score


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--watch',action='store_true');a=p.parse_args()
    config=read(a.config);cases=['116','153','141','120','142','159','115','190','105','109','070','135','137','149']
    while True:
        completed=0
        for number in cases:
            case=next((ROOT/'cases').glob('case-'+number+'-*'))
            for model in ['deepseek','qwen']:
                parent=case/'evaluation_runtime/experiment_v1'/f'{model}_judged';out=parent.with_name(f'{model}_judged_02')
                if (out/'score_result.json').exists():completed+=1;continue
                if out.exists() or not (parent/'score_result.json').exists():continue
                if (parent/'case_gate_adaptation.json').exists():completed+=1;continue
                try:
                    result=finalize(case,parent,out,config);print('GATES_DONE',number,model,len(result['unresolved']),flush=True);completed+=1
                except Exception as exc:
                    write(out/'finalize_error.json',{'error_type':type(exc).__name__,'reason':str(exc) if isinstance(exc,ValueError) else 'Gate finalization failed'})
                    print('GATES_ERROR',number,model,type(exc).__name__,flush=True)
        if not a.watch or completed==28:break
        time.sleep(10)


if __name__=='__main__':main()
