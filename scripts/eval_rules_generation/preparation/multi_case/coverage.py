"""Audit scheduled captures, separate from business/visual sufficiency."""
from collections import defaultdict


def audit_steps(plan, packet):
    """Every scheduled capture must have its own observed step instance.

    This does not decode generation numbers or certify real branch semantics.
    Physical trajectories have their own actual input audit and sufficiency;
    ordinary script position sampling is never promoted to physical drag.
    """
    observed=defaultdict(set)
    hit_failures=[]
    previous_actions={}
    for sample in packet['samples']:
        iteration=sample.get('iteration',{})
        for state in sample['state_templates']:
            if 'step_index' in iteration:observed[state].add(iteration['step_index'])
        scenarios={plan['state_templates'][s]['scenario'] for s in sample['state_templates']}
        if len(scenarios)==1:
            scenario=next(iter(scenarios))
            actions=sample.get('action_log',[])
            previous=previous_actions.get(scenario,0)
            for action in actions[previous:]:
                if action.get('actual_hit_test',{}).get('target_hit') is False:
                    hit_failures.append({'sample_id':sample['sample_id'],'scenario':scenario,'action':action,
                        'cause_status':'UNKNOWN; may be evaluator coordinates or intended/model-side blocking; never infer FAIL here'})
            previous_actions[scenario]=len(actions)
    gaps=[]
    for scenario_name,scenario in plan['scenarios'].items():
        if scenario['driver']!='action_sequence':continue
        for index,step in enumerate(scenario['steps']):
            if step['action'] in {'wheel','scrollbar_drag'}:continue
            for state in step.get('capture_states',[]):
                if index not in observed[state]:
                    gaps.append({'scenario':scenario_name,'state_template':state,'step_index':index,
                                 'reason':'MISSING_SCHEDULED_CAPTURE_INSTANCE'})
    for condition in packet['conditions']:
        missing=[g for g in gaps if g['state_template'] in next(
            c['required_states'] for c in plan['conditions'] if c['evidence_id']==condition['evidence_id'])]
        if missing:
            condition['capture_status']='INCOMPLETE'
            condition['capture_gaps'].extend(missing)
        condition['execution_coverage_status']='INCOMPLETE' if missing else 'DECLARED_CAPTURE_STEPS_PRESENT'
        condition['semantic_iteration_coverage']='NOT_VERIFIED; step/member association does not certify painted state, full generation/counter sequence or all semantic branches'
    if any(c['capture_status']!='CAPTURED' for c in packet['conditions']):packet['collector_status']='INCOMPLETE'
    packet['execution_coverage_audit']={'missing_scheduled_captures':gaps,'observed_pointer_misses':hit_failures,
        'boundary':'finite scheduled ordinary captures only; physical phases and semantic iteration need independent validation'}
    return packet['execution_coverage_audit']
