"""Audit existing GT captures and refresh derived handoff; never replay HTML."""
from pathlib import Path
from .batch import CASE_ORDER, ROOT
from .coverage import audit_steps
from .handoff import judge_handoff
from .environment_review import environment_gaps
from ..evidence_packet import validate_packet
from ..compiler import digest
from ..policy import read_json
from .storage import save_json


def finalize(case):
    directory=case/'evaluation_preparation/v1'
    out=directory/'gt_acquisition_diagnostic'
    plan=read_json(directory/'acquisition_plan.json')
    packet=read_json(out/'evidence_packet.json')
    if packet['plan_sha256'] != digest(directory/'acquisition_plan.json'):
        raise ValueError('diagnostic belongs to another acquisition plan')
    # Raw samples, images and their original packet remain immutable. Only the
    # derived diagnostic/check and request example are refreshed from them.
    raw_status=packet['collector_status']
    audit=audit_steps(plan,packet)
    validate_packet(packet,out)
    check=read_json(out/'acquisition_check.json')
    check.update(status=packet['collector_status'],raw_packet_collector_status=raw_status,
                 execution_coverage_audit=audit,known_sampling_limits=plan['sampling'].get('sampling_gaps',[]))
    check['counts']['captured_conditions']=sum(c['capture_status']=='CAPTURED' for c in packet['conditions'])
    check['incomplete']=[{'evidence_id':c['evidence_id'],'gaps':c['capture_gaps']} for c in packet['conditions'] if c['capture_status']!='CAPTURED']
    check['sufficiency']='NOT_JUDGED'
    check['evaluator_environment_gaps']=environment_gaps(plan,packet,out)
    check['blocked_environment_evidence']=sorted({e for g in check['evaluator_environment_gaps'] for e in g['affected_evidence']})
    save_json(out/'acquisition_check.json',check)
    judge_id=next((c['evidence_id'] for c in plan['conditions'] if c['judge_request_plan']),None)
    if judge_id:save_json(out/'judge_input_example.json',judge_handoff(plan,packet,judge_id,out))
    return {'case_id':case.name,'status':check['status'],'counts':check['counts'],
            'pointer_misses':len(audit['observed_pointer_misses']),
            'missing_step_captures':len(audit['missing_scheduled_captures'])}


def main():
    for i in CASE_ORDER:
        case=next((ROOT/'cases').glob('case-'+i+'-*'))
        if (case/'evaluation_preparation/v1/gt_acquisition_diagnostic/evidence_packet.json').exists():
            print(__import__('json').dumps(finalize(case),ensure_ascii=False),flush=True)


if __name__=='__main__':main()
