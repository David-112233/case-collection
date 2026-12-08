"""Explicit source-choice Evidence branches and native disabled dependencies.

One compiled Judge atom still represents all frozen source choices. Branches
only expose that existing quantifier; they add no Requirement or threshold.
Only a native disabled fact that actually prevents entering a choice state
can establish its dependency. API errors, missing images and visual uncertainty
stay unresolved even when another branch has a confirmed model failure.
"""
from __future__ import annotations

import copy

from .causal_bindings import _declaration, _atom, _rows, _stable


DISABLED = {'NATIVE_CONTROL_EFFECTIVELY_DISABLED', 'NATIVE_OPTION_EFFECTIVELY_DISABLED'}
MISSING = {'MISSING_SOURCE_CHOICE_STATE', 'SOURCE_CHOICE_NOT_YET_CAPTURED'}


def _refs(item):
    return item.get('evidence_refs', []) or (['sample:' + s for s in item.get('sample_ids', [])]
                                           + ['asset:' + a for a in item.get('asset_ids', [])])


def _branch_results(atom, row, target, candidate, choices):
    members = atom.get('members', [])
    leaves = []
    if not members:
        return {}, 'placeholder'
    for member in members:
        if member.get('candidate_id') != candidate or member.get('target', target) != target:
            raise ValueError('Judge member identity does not match the declared control')
        if isinstance(member.get('branch_results'), list):
            nested = member['branch_results']
        elif member.get('branch_id') is not None:
            nested = [member]
        else:
            raise ValueError('Existing unpartitioned Judge result retained; cannot invent per-choice conclusions')
        for branch in nested:
            leaf = copy.deepcopy(branch)
            leaf.update(target=target, candidate_id=candidate)
            leaf['evidence_refs'] = list(_refs(leaf))
            leaves.append(leaf)
    ids = [x.get('branch_id') for x in leaves]
    if len(ids) != len(set(ids)) or not set(ids) <= set(choices):
        raise ValueError('Duplicate or unknown Judge choice branch')
    return {x['branch_id']: x for x in leaves}, 'partitioned'


def _verified_disabled(gap, branch, packet, target, options_target):
    if (gap.get('type') not in DISABLED or gap.get('blocks_requested_state') is not True
            or gap.get('identity_complete') is not True or gap.get('branch_id') != branch['branch_id']
            or gap.get('source_choice') != branch['source_choice'] or gap.get('control_candidate_id') != branch['control_candidate_id']
            or gap.get('attempt_id') != branch['attempt_id'] or gap.get('before_sample_id') != branch['before_sample_id']):
        return None
    sample = next((s for s in packet['samples'] if s['sample_id'] == gap['before_sample_id']), None)
    if sample is None or not _stable(sample):
        return None
    observed = sample.get('native_action_observation', {})
    control = packet['resolution']['targets'].get(target, {})
    options = packet['resolution']['targets'].get(options_target, {})
    if (observed.get('tag') != 'select' or control.get('status') != 'RESOLVED' or control.get('scope_complete') is not True
            or len(control.get('members', [])) != 1 or control['members'][0]['candidate_id'] != gap['control_candidate_id']
            or options.get('status') != 'RESOLVED' or options.get('scope_complete') is not True):
        return None
    raw_options = observed.get('options', [])
    if (len(raw_options) != len(options['members'])
            or {o.get('candidate_id') for o in raw_options} != {m['candidate_id'] for m in options['members']}):
        return None
    selected = [o for o in raw_options if o.get('candidate_id') == gap.get('option_candidate_id')
                and o.get('index') == gap.get('option_index') and o.get('text') == branch['source_choice']]
    if len(selected) != 1 or observed.get('selected_index') == gap.get('option_index'):
        return None  # An already observable state is not blocked by inability to change into it.
    option = selected[0]
    nodes = sample.get('snapshot', {}).get('targets', {}).get(target, [])
    if len(nodes) != 1 or nodes[0].get('candidate_id') != gap['control_candidate_id'] or nodes[0].get('status') != 'CAPTURED':
        return None
    captured = nodes[0].get('control') or {}
    if gap['type'] == 'NATIVE_CONTROL_EFFECTIVELY_DISABLED':
        if observed.get('effective_disabled') is not True or captured.get('effective_disabled') is not True:
            return None
        identity, branch_id = gap['control_candidate_id'], 'native-control-disabled'
    else:
        matches = [o for o in captured.get('options', []) if o.get('actual_index', o.get('index')) == gap['option_index']]
        if option.get('effective_disabled') is not True or len(matches) != 1 or matches[0].get('effective_disabled') is not True:
            return None
        identity, branch_id = gap['option_candidate_id'], 'native-option-disabled:' + gap['option_candidate_id']
    return {'sample': sample, 'candidate_id': identity, 'branch_id': branch_id,
            'fact': {'type': gap['type'], 'candidate_id': identity, 'control_candidate_id': gap['control_candidate_id'],
                     'option_candidate_id': gap['option_candidate_id'], 'option_index': gap['option_index'],
                     'source_choice': branch['source_choice'], 'before_sample_id': sample['sample_id'],
                     'effective_disabled': True}}


def _missing_only(leaf, placeholder):
    if leaf.get('verdict') != 'UNRESOLVED':
        return False
    if placeholder:
        return True
    gaps = leaf.get('independent_unresolved', []) or leaf.get('capture_gaps', [])
    if leaf.get('missing_state_only') is True and not gaps:
        return True
    return bool(gaps) and all(isinstance(g, dict) and g.get('type') in MISSING
                             and g.get('branch_id') == leaf.get('branch_id') for g in gaps)


def adapt(compiled, acquisition_plan, packet, condition_rows, dependency_plan):
    """Return {condition_rows, dependencies, audit, judge_branches}, preserving inputs."""
    rows = copy.deepcopy(condition_rows)
    result = {'contract_version': 'dependency-choice-branches/1.0', 'condition_rows': rows,
              'dependencies': [], 'audit': [], 'judge_branches': []}
    declaration = dependency_plan.get('native_selection')
    if not declaration:
        return result
    try:
        if (compiled['case_id'] != packet['case_id'] or compiled['case_id'] != dependency_plan['case_id']
                or compiled['sources']['input_sha256'] != dependency_plan['sources']['input_sha256']
                or compiled['sources']['manual_sha256'] != dependency_plan['sources']['manual_sha256']
                or packet['subject']['input_sha256'] != compiled['sources']['input_sha256']
                or not packet['subject'].get('output_sha256')):
            raise ValueError('native dependency source or subject identity mismatch')
        source_decl = _declaration(compiled, declaration['upstream'])
        _declaration(compiled, declaration['downstream'])
        lookup = _rows(rows)
        upstream_row, upstream_atom = _atom(lookup, declaration['upstream'])
        downstream_row, downstream_atom = _atom(lookup, declaration['downstream'])
        choices = acquisition_plan['scenarios'][declaration['scenario']]['source_choices']
        expected = _declaration(compiled, declaration['choice_source']).get('expected')
        if choices != expected or len(set(choices)) != len(choices):
            raise ValueError('choice branches do not equal frozen source inventory')
        target, option_target = declaration['target'], declaration['options_target']
        resolved = packet['resolution']['targets'].get(target, {})
        if resolved.get('status') != 'RESOLVED' or len(resolved.get('members', [])) != 1 or resolved.get('scope_complete') is not True:
            raise ValueError('one resolved control required for branch identity')
        candidate = resolved['members'][0]['candidate_id']
        existing, mode = _branch_results(downstream_atom, downstream_row, target, candidate, choices)
        outcomes = [o for o in packet.get('scenario_outcomes', []) if o.get('scenario') == declaration['scenario']]
        if len(outcomes) != 1 or outcomes[0].get('driver_contract') != 'native-source-choice-actions/1.0':
            raise ValueError('typed selection outcome unavailable')
        outcome = outcomes[0]
        branches = outcome.get('selection_branches', [])
        if [b.get('source_choice') for b in branches] != choices:
            raise ValueError('typed action outcome must retain every source choice in declared order')
        samples = {s['sample_id']: s for s in packet['samples']}
        by_choice = {b['source_choice']: b for b in branches}
        leaves = []
        original_atom = copy.deepcopy(downstream_atom)
        for choice in choices:
            branch = by_choice[choice]
            leaf = copy.deepcopy(existing.get(choice)) if choice in existing else {
                'target': target, 'candidate_id': candidate, 'branch_id': choice, 'verdict': 'UNRESOLVED',
                'reason': 'Frozen source-choice visibility branch awaits its own evidence/Judge.', 'evidence_refs': []}
            leaf['source_choice'] = choice
            state_samples = [samples[sid] for sid in branch.get('state_sample_ids', []) if sid in samples]
            # Existing observed states (including disabled current selections)
            # remain eligible for their own visual Judge. Presence is not PASS.
            if state_samples:
                result['judge_branches'].append({'evidence_id': downstream_row['evidence_id'], 'atom_id': declaration['downstream']['atom_id'],
                    'target': target, 'candidate_id': candidate, 'branch_id': choice, 'source_choice': choice,
                    'sample_ids': [s['sample_id'] for s in state_samples], 'asset_ids': list(dict.fromkeys(a for s in state_samples for a in s['asset_ids'])),
                    'status': 'READY_FOR_SUFFICIENCY_REVIEW' if all(_stable(s) for s in state_samples) else 'UNRESOLVED_CAPTURE'})
            gaps = [g for g in outcome.get('action_gaps', []) if g.get('gap_id') in branch.get('gap_ids', [])]
            verified = [(g, _verified_disabled(g, branch, packet, target, option_target)) for g in gaps]
            verified = [(g, proof) for g, proof in verified if proof is not None]
            if len(verified) == 1 and not state_samples and _missing_only(leaf, mode == 'placeholder' and not downstream_row.get('judge_result')):
                gap, proof = verified[0]
                source_members = upstream_atom.setdefault('members', [])
                if not source_members and upstream_atom.get('verdict') == 'UNRESOLVED':
                    prior = {k: copy.deepcopy(v) for k, v in upstream_atom.items() if k != 'members'}
                    prior['reason'] = 'Prior independent control evaluation remains unresolved.'
                    prior['preserved_prior_evaluation'] = True
                    source_members.append(prior)
                source_key = (proof['candidate_id'], proof['branch_id'])
                source_matches = [m for m in source_members if (m.get('candidate_id'), m.get('branch_id')) == source_key]
                if not source_matches:
                    failure = {'candidate_id': proof['candidate_id'], 'target': target if gap['type'] == 'NATIVE_CONTROL_EFFECTIVELY_DISABLED' else option_target,
                        'branch_id': proof['branch_id'], 'verdict': 'FAIL', 'observed_fact': proof['fact'],
                        'reason': 'Browser-confirmed native disabled control/option prevents the declared selection.',
                        'evidence_refs': ['sample:' + proof['sample']['sample_id']], 'native_action_fact': True}
                    source_members.append(failure)
                elif len(source_matches) != 1 or source_matches[0].get('verdict') != 'FAIL':
                    raise ValueError('ambiguous native failure leaf identity')
                upstream_atom['verdict'] = 'FAIL'
                upstream_atom['evidence_refs'] = list(dict.fromkeys(ref for member in source_members for ref in _refs(member)))
                upstream_row['verdict'] = 'FAIL'
                leaf['typed_blockage'] = {'type': gap['type'], 'gap_id': gap['gap_id'], 'source_choice': choice,
                                          'before_sample_id': proof['sample']['sample_id']}
                # Only this missing-state mirror can be explained by the causal
                # link. Other visual/API/capture gaps stay in the raw response.
                leaf['dependency_capture_gaps'] = copy.deepcopy(leaf.get('independent_unresolved', []))
                result['dependencies'].append({'confirmed': True, 'subject_sha256': packet['subject']['output_sha256'],
                    'upstream': {k: declaration['upstream'][k] for k in ('requirement_id', 'condition_id', 'atom_id')} | {
                        'member_id': proof['candidate_id'], 'branch_id': proof['branch_id']},
                    'downstream': {k: declaration['downstream'][k] for k in ('requirement_id', 'condition_id', 'atom_id')} | {
                        'member_id': candidate, 'branch_id': choice},
                    'reason': declaration['causal_reason'], 'evidence_refs': ['sample:' + proof['sample']['sample_id'], 'action-gap:' + gap['gap_id']],
                    'binding_rule_id': declaration['id'], 'typed_cause': gap['type']})
            leaves.append(leaf)
        downstream_atom['before_choice_branching'] = original_atom
        downstream_atom['members'] = leaves
        downstream_atom['verdict'] = 'FAIL' if any(m['verdict'] == 'FAIL' for m in leaves) else 'UNRESOLVED' if any(m['verdict'] == 'UNRESOLVED' for m in leaves) else 'PASS'
        downstream_atom['evidence_refs'] = list(dict.fromkeys(ref for member in leaves for ref in _refs(member)))
        downstream_row['verdict'] = downstream_atom['verdict']
        downstream_row['choice_branch_contract'] = 'frozen-source-choices/1.0'
        result['audit'].append({'status': 'BRANCHED', 'branch_count': len(leaves), 'confirmed_blocked_branches': len(result['dependencies'])})
    except (ValueError, KeyError, StopIteration, TypeError) as exc:
        # Atomic adaptation: a malformed declaration/partial conversion must
        # not leak verdict changes without its supporting branch links.
        result.update(condition_rows=copy.deepcopy(condition_rows), dependencies=[], judge_branches=[])
        result['audit'].append({'status': 'NOT_ESTABLISHED', 'reason': str(exc) or type(exc).__name__})
    return result
