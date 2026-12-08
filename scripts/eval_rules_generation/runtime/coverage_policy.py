"""Source-bound declarations for the existing same-view coverage semantics."""
from copy import deepcopy


def attach_coverage_policy(envelope, plan, evidence_id, partition_plan):
    table = partition_plan.get('coverage_policy_by_evidence', {})
    if not isinstance(table, dict):
        raise ValueError('coverage policy table must be an object')
    conditions = {c['evidence_id']: c for c in plan['conditions']}
    if set(table) - set(conditions) or table and partition_plan.get('case_id') != plan['case_id']:
        raise ValueError('coverage policy references another case or unknown Evidence')
    for key, declaration in table.items():
        condition = conditions[key]
        if (not isinstance(declaration, dict)
                or set(declaration) != {'source_condition', 'same_view_target_sets', 'rationale'}
                or declaration['source_condition'] != condition.get('source_check')
                or not isinstance(declaration['rationale'], str) or not declaration['rationale'].strip()):
            raise ValueError('coverage policy requires exact source condition and explicit rationale')
        groups = declaration['same_view_target_sets']
        subjects = condition.get('judge_request_plan', {}).get('targets', condition['targets'])
        if (not isinstance(groups, list) or any(not isinstance(group, list) or not group
                or any(not isinstance(target, str) for target in group)
                or len(group) != len(set(group)) or not set(group) <= set(subjects) for group in groups)
                or len({tuple(sorted(group)) for group in groups}) != len(groups)):
            raise ValueError('coverage policy contains unknown, empty or duplicate target groups')
        if key in partition_plan.get('target_roles_by_evidence', {}):
            raise ValueError('coverage policy cannot replace an explicit target-role contract')
    if evidence_id not in table:
        return envelope
    if 'role_contract' in envelope:
        raise ValueError('coverage policy cannot replace an explicit target-role contract')
    declaration = table[evidence_id]
    if any(not set(group) <= set(envelope['resolution']) for group in declaration['same_view_target_sets']):
        raise ValueError('coverage policy target absent from actual subjects')
    policy = {'same_view_target_sets': deepcopy(declaration['same_view_target_sets'])}
    if ('coverage_policy' in envelope and envelope['coverage_policy'] != policy
            or 'coverage_policy_declaration' in envelope and envelope['coverage_policy_declaration'] != declaration):
        raise ValueError('conflicting existing coverage declaration')
    envelope['coverage_policy'] = policy
    envelope['coverage_policy_declaration'] = deepcopy(declaration)
    return envelope
