"""Bind only explicitly declared, evidenced DEC-029 dependencies.

No rule is inferred from prose, reason strings, a whole Requirement verdict,
or an evaluator exception. This adapter returns dependency links; it does not
change evidence or verdicts. Missing typed facts remain unsupported/UNRESOLVED.
"""
from __future__ import annotations

from typing import Any


def _rows(rows: list[dict]) -> dict:
    out = {}
    for row in rows:
        key = (row.get('requirement_id'), row.get('condition_id'))
        if key in out:
            raise ValueError('duplicate condition identity')
        out[key] = row
    return out


def _atom(rows: dict, endpoint: dict) -> tuple[dict, dict]:
    row = rows[(endpoint['requirement_id'], endpoint['condition_id'])]
    atoms = [a for a in row['atoms'] if a.get('atom_id') == endpoint['atom_id']]
    if len(atoms) != 1:
        raise ValueError('missing or duplicate declared atom')
    return row, atoms[0]


def _leaves(atom: dict) -> list[dict]:
    return atom.get('members') or [atom]


def _ref(item: dict) -> list[str]:
    return item.get('evidence_refs', [])


def _endpoint(base: dict, leaf: dict) -> dict:
    out = {k: base[k] for k in ('requirement_id', 'condition_id', 'atom_id')}
    for source, dest in (('candidate_id', 'member_id'), ('sample_id', 'sample_id'), ('branch_id', 'branch_id')):
        if leaf.get(source) is not None:
            out[dest] = leaf[source]
    return out


def _stable(sample: dict) -> bool:
    return sample.get('capture_status') == 'CAPTURED' and sample.get('stability', {}).get('status') == 'PASS'


def _declaration(compiled: dict, endpoint: dict) -> dict:
    req = next(r for r in compiled['requirements'] if r['id'] == endpoint['requirement_id'])
    cond = next(c for c in req['conditions'] if c['id'] == endpoint['condition_id'])
    if endpoint['atom_id'] == 'J1':
        atom = cond.get('judge') or {}
    else:
        atom = next(a for a in cond['assertions'] if a['id'] == endpoint['atom_id'])
    if atom.get('property') != endpoint['property'] or atom.get('predicate') != endpoint['predicate']:
        raise ValueError('compiled predicate/property changed')
    return atom


def _initial(rule: dict, compiled: dict, acquisition: dict, packet: dict, rows: dict) -> list[tuple[dict, dict, list[str]]]:
    upstream_row, atom = _atom(rows, rule['upstream'])
    source_decl = _declaration(compiled, rule['upstream'])
    if source_decl.get('expected') != rule['expected_initial_selection']:
        raise ValueError('initial selection expectation changed')
    target = packet['resolution']['targets'].get(rule['target'], {})
    if target.get('status') != 'RESOLVED' or target.get('scope_complete') is not True or len(target.get('members', [])) != 1:
        raise ValueError('initial control identity/scope not established')
    candidate = target['members'][0]['candidate_id']
    sample_map = {s['sample_id']: s for s in packet['samples']}
    failures = []
    for leaf in _leaves(atom):
        sample = sample_map.get(leaf.get('sample_id'), {})
        nodes = sample.get('snapshot', {}).get('targets', {}).get(rule['target'], [])
        if (leaf.get('verdict') == 'FAIL' and _ref(leaf) and leaf.get('candidate_id') == candidate
                and _stable(sample) and rule['initial_state'] in sample.get('state_templates', [])
                and not sample.get('supplemental_view') and len(nodes) == 1
                and nodes[0].get('candidate_id') == candidate
                and any(a.get('selected_before_any_selection') is True for a in sample.get('action_log', []))):
            observed = nodes[0].get('control', {}).get('selected_text')
            if isinstance(observed, str) and observed == leaf.get('observed') and observed != rule['expected_initial_selection']:
                failures.append((leaf, sample))
    if len(failures) != 1:
        raise ValueError('one untouched, evidenced initial selection failure required')
    upstream, sample = failures[0]
    outputs = []
    for downstream in rule['downstream']:
        _declaration(compiled, downstream)
        _, target_atom = _atom(rows, downstream)
        if downstream['binding'] == 'initial_state_applicability_false':
            state = downstream['state']
            fact = sample.get('state_applicability', {}).get(state, {})
            if not (fact.get('condition_met') is False and fact.get('required_initial_text') == rule['expected_initial_selection']
                    and fact.get('observed_initial_text') == upstream['observed']):
                continue
            leaves = [x for x in _leaves(target_atom) if x.get('verdict') == 'UNRESOLVED'
                      and x.get('sample_id') == sample['sample_id'] and x.get('observed') == fact]
        elif downstream['binding'] == 'unique_complete_comparison_missing_initial_baseline':
            # This assertion is one comparison across a complete declared state
            # set. Any independent collection gap prevents collapsing it.
            leaves = _leaves(target_atom)
            if len(leaves) != 1 or leaves[0].get('verdict') != 'UNRESOLVED':
                continue
            source_choices = acquisition['scenarios'][downstream['scenario']]['source_choices']
            linked = next(c for c in packet['conditions'] if c['evidence_id'] == downstream['requirement_id'] + '.' + downstream['condition_id'])
            samples = [sample_map[sid] for sid in linked['sample_ids'] if sid in sample_map]
            trials = [s for s in samples if downstream['state'] in s.get('state_templates', [])]
            if (sample['sample_id'] not in linked['sample_ids'] or any(not _stable(s) for s in samples)
                    or any(sum(s.get('iteration', {}).get('source_choice') == choice for s in trials) != 1 for choice in source_choices)):
                continue
            if any((s.get('snapshot', {}).get('targets', {}).get(rule['target']) or [{}])[0].get('control', {}).get('selected_text')
                   != s.get('iteration', {}).get('source_choice') for s in trials):
                continue
        else:
            raise ValueError('unsupported declared initial-state binding')
        if len(leaves) == 1:
            outputs.append((_endpoint(rule['upstream'], upstream), _endpoint(downstream, leaves[0]), _ref(upstream)))
    return outputs


def _hover(rule: dict, compiled: dict, acquisition: dict, packet: dict, rows: dict) -> list[tuple[dict, dict, list[str]]]:
    _declaration(compiled, rule['upstream'])
    _declaration(compiled, rule['downstream'])
    source_row, atom = _atom(rows, rule['upstream'])
    downstream_row, downstream = _atom(rows, rule['downstream'])
    response = source_row.get('judge_result', {})
    if response.get('evidence_id') != source_row['evidence_id']:
        raise ValueError('validated member Judge response unavailable')
    reviews = {r['sample_id']: r for r in response.get('sample_reviews', [])}
    samples = {s['sample_id']: s for s in packet['samples']}
    targets = packet['resolution']['targets'].get(rule['target'], {})
    if targets.get('status') != 'RESOLVED' or targets.get('scope_complete') is not True:
        raise ValueError('hover group identity/scope unavailable')
    member_ids = {m['candidate_id'] for m in targets['members']}
    outputs = []
    for leaf in _leaves(atom):
        fact = leaf.get('observed_fact', {})
        member = leaf.get('candidate_id')
        if (leaf.get('verdict') != 'FAIL' or not _ref(leaf) or member not in member_ids
                or fact.get('type') != 'NO_HOVER_FEEDBACK' or fact.get('candidate_id') != member):
            continue
        cycle = fact.get('cycle_id')
        before, entered = (samples.get(fact.get(key), {}) for key in ('before_sample_id', 'entered_sample_id'))
        valid = True
        for sample, state in ((before, rule['before_state']), (entered, rule['entered_state'])):
            review = reviews.get(sample.get('sample_id'), {})
            valid = valid and (_stable(sample) and state in sample.get('state_templates', [])
                and sample.get('iteration', {}).get('member_id') == member and bool(cycle)
                and sample.get('iteration', {}).get('cycle_id') == cycle
                and review.get('sufficient') is True and bool(review.get('asset_ids'))
                and set(review['asset_ids']) <= set(sample.get('asset_ids', [])))
        if not valid or not any(a.get('action') == 'hover' and a.get('actual_hover') is True and a.get('member_id') == member for a in entered.get('action_log', [])):
            continue
        recovery = downstream_row.get('judge_result', {})
        recovery_reviews = {r['sample_id']: r for r in recovery.get('sample_reviews', [])}
        left = [s for s in packet['samples'] if rule['left_state'] in s.get('state_templates', [])
                and s.get('iteration', {}).get('member_id') == member and s.get('iteration', {}).get('cycle_id') == cycle]
        if len(left) != 1 or not _stable(left[0]) or not any(a.get('action') == 'leave' and a.get('actual_hover') is False
                and a.get('member_id') == member for a in left[0].get('action_log', [])):
            continue
        # A genuine collection/API sufficiency failure must survive even when
        # another upstream model failure is known.
        if recovery.get('evidence_id') != downstream_row['evidence_id'] or any(
                recovery_reviews.get(s['sample_id'], {}).get('sufficient') is not True
                or not recovery_reviews[s['sample_id']].get('asset_ids')
                or not set(recovery_reviews[s['sample_id']]['asset_ids']) <= set(s.get('asset_ids', []))
                for s in (before, entered, left[0])):
            continue
        matching_response = [x for x in response.get('member_results', []) if x.get('candidate_id') == member and x.get('target') == rule['target']]
        if len(matching_response) != 1 or matching_response[0].get('observed_fact') != fact or matching_response[0].get('verdict') != 'FAIL':
            continue
        leaves = [x for x in _leaves(downstream) if x.get('candidate_id') == member and x.get('verdict') == 'UNRESOLVED']
        if len(leaves) == 1:
            outputs.append((_endpoint(rule['upstream'], leaf), _endpoint(rule['downstream'], leaves[0]),
                            list(dict.fromkeys(_ref(leaf) + ['sample:' + before['sample_id'], 'sample:' + entered['sample_id']]))))
    return outputs


def bind(compiled: dict[str, Any], acquisition_plan: dict[str, Any], packet: dict[str, Any],
         condition_rows: list[dict[str, Any]], dependency_plan: dict[str, Any]) -> dict[str, Any]:
    """Return auditable links accepted by aggregate_scores.aggregate."""
    result = {'contract_version': 'causal-bindings/1.0', 'dependencies': [], 'audit': [],
              'subject_sha256': packet.get('subject', {}).get('output_sha256'),
              'limitations': dependency_plan.get('unsupported', [])}
    identities = dependency_plan.get('sources', {})
    if (dependency_plan.get('case_id') != compiled.get('case_id') or packet.get('case_id') != compiled.get('case_id')
            or identities.get('input_sha256') != compiled.get('sources', {}).get('input_sha256')
            or identities.get('manual_sha256') != compiled.get('sources', {}).get('manual_sha256')
            or packet.get('subject', {}).get('input_sha256') != identities.get('input_sha256')
            or not result['subject_sha256']):
        result['audit'].append({'status': 'UNRESOLVED', 'reason': 'Dependency declaration/source/subject identity mismatch.'})
        return result
    try:
        rows = _rows(condition_rows)
    except ValueError as exc:
        result['audit'].append({'status': 'UNRESOLVED', 'reason': str(exc)})
        return result
    for rule in dependency_plan.get('rules', []):
        try:
            adapter = {'initial_selection_mismatch': _initial, 'typed_hover_feedback_absent': _hover}.get(rule.get('kind'))
            if adapter is None:
                raise ValueError('unsupported typed causal adapter')
            links = adapter(rule, compiled, acquisition_plan, packet, rows)
            for upstream, downstream, refs in links:
                result['dependencies'].append({'confirmed': True, 'subject_sha256': result['subject_sha256'],
                    'upstream': upstream, 'downstream': downstream, 'reason': rule['causal_reason'],
                    'evidence_refs': refs + ['dependency-plan:' + rule['id']], 'binding_rule_id': rule['id']})
            result['audit'].append({'rule_id': rule['id'], 'status': 'BOUND' if links else 'NOT_ESTABLISHED', 'link_count': len(links)})
        except (ValueError, KeyError, StopIteration, TypeError) as exc:
            result['audit'].append({'rule_id': rule.get('id'), 'status': 'NOT_ESTABLISHED', 'reason': str(exc) or type(exc).__name__})
    return result
