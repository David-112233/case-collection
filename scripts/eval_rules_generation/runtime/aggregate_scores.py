"""Strict Evidence aggregation and DEC-038 severity scoring (evidence-severity/1.0).

Each mandatory Evidence is PASS / FAIL / UNRESOLVED. A FAIL deducts its validated
severity (light 0.5 / medium 1 / severe 1.5); Evidence in the same Requirement
add up. D = max(0, 10 - sum); Final = max(0, weighted D1/D2 - 2 * independent
ordinary gates). A FAIL without a validated severity is never imputed: it blocks
the formal score. Requirements only group conditions and report subtotals. The
retired v5.2 "2 points per failed Requirement" formula is not computed.

Formal publication is opt-in and requires all publication flags enabled,
release_ready, identity_valid, environment_valid, a model_output subject_kind,
and its subject_sha256. GT and synthetic runs always remain diagnostic.

DEC-029 dependencies are evaluator-authored declarations, never NLP guesses:
{confirmed: true, subject_sha256, reason, evidence_refs, upstream: endpoint,
 downstream: endpoint}. An endpoint supplies requirement_id, condition_id,
 atom_id and, for member/branch observations, member_id, branch_id/sample_id.
Only a uniquely identified evidenced FAIL can turn its explicitly blocked
UNRESOLVED dependent into FAIL. Independent missing evidence survives.
"""
from __future__ import annotations

import copy
from collections import Counter
from typing import Any


VERDICTS = {'PASS', 'FAIL', 'UNRESOLVED', 'NOT_APPLICABLE'}
POLICY_VERSION = 'model-dependency-fail/1.0'
SCORING_VERSION = 'evidence-severity/1.0'
SEVERITY_DEDUCTIONS = {'light': 0.5, 'medium': 1.0, 'severe': 1.5}
# DEC-049 opt-in scale: a grade carrying this scale deducts its own in-band value.
CONTINUOUS_SCALE = 'continuous-band/1.0'
SEVERITY_BANDS = {'light': (0.25, 0.75), 'medium': (0.75, 1.25), 'severe': (1.25, 1.75)}


def _scoring_problems(scoring: dict, present: set[str]) -> list[str]:
    problems = []
    if scoring.get('mode') != 'evidence_severity':
        problems.append('Scoring config is not evidence_severity (DEC-038); the legacy Requirement formula is retired.')
        return problems
    deductions = scoring.get('severity_deductions') or {}
    if {k: float(v) for k, v in deductions.items()} != SEVERITY_DEDUCTIONS:
        problems.append('Severity deductions differ from the approved 0.5 / 1 / 1.5.')
    if scoring.get('dimension_base') != 10 or scoring.get('dimension_floor') != 0 or scoring.get('final_floor') != 0:
        problems.append('Dimension base or floors differ from the approved 10 / 0 / 0.')
    if present == {'static', 'dynamic'} and (scoring.get('static_weight'), scoring.get('dynamic_weight')) != (0.5, 0.5):
        problems.append('Dimension weights differ from the approved 0.5 / 0.5.')
    gate = scoring.get('ordinary_independent_gate_penalty',
                       scoring.get('gates', {}).get('ordinary', {}).get('penalty_per_independent_violation'))
    if gate != 2:
        problems.append('Ordinary gate penalty is not the approved value 2.')
    return problems


def _allowed_grade(grade: dict) -> bool:
    level = grade.get('level')
    deduction = grade.get('deduction')
    if not (grade.get('status') == 'SCORED' and level in SEVERITY_DEDUCTIONS
            and isinstance(deduction, (int, float)) and not isinstance(deduction, bool)):
        return False
    if grade.get('deduction_scale') == CONTINUOUS_SCALE:
        low, high = SEVERITY_BANDS[level]
        return low <= float(deduction) <= high and round(float(deduction), 2) == float(deduction)
    return float(deduction) == SEVERITY_DEDUCTIONS[level]


def _direct_fail_facts(condition: dict) -> list[str]:
    """Direct fact ids of a failed condition; DEC-029 dependency failures are not deduplicated."""
    facts = set()
    for atom in condition.get('atoms', []):
        for item in [atom] + atom.get('members', []):
            if item.get('verdict') == 'FAIL' and not item.get('model_dependency_failure'):
                facts.update(item.get('fact_ids', []))
    return sorted(facts)


def _combine(states: list[str]) -> str:
    active = [state for state in states if state != 'NOT_APPLICABLE']
    if 'FAIL' in active:
        return 'FAIL'
    if not active or any(state != 'PASS' for state in active):
        return 'UNRESOLVED'
    return 'PASS'


def _refs(item: dict) -> list[Any]:
    return item.get('evidence_refs', []) or item.get('asset_ids', [])


def _superseded(atom: dict, row: dict, declaration: dict) -> bool:
    return (atom.get('superseded_by') == 'J1' and atom.get('verdict') == 'UNRESOLVED'
            and (declaration.get('judge') or {}).get('mode') == 'fallback'
            and row.get('judge_mode') == 'fallback'
            and any(a.get('atom_id') == 'J1' and a.get('verdict') in {'PASS', 'FAIL'} for a in row['atoms'])
            and not any(m.get('verdict') == 'FAIL' for m in atom.get('members', [])))


def _leaf_gaps(item: dict, path: str) -> list[dict]:
    gaps = []
    if item.get('verdict') == 'UNRESOLVED':
        gaps.append({'path': path, 'reason': item.get('reason', 'Unresolved fact.')})
    for gap in item.get('independent_unresolved', []):
        if not _resolved_native_branch_gap(gap, [item]):
            gaps.append({'path': path + '/independent', 'reason': gap})
    for index, member in enumerate(item.get('members', [])):
        gaps.extend(_leaf_gaps(member, path + '/member:' + str(index)))
    return gaps


def _resolved_native_branch_gap(gap: Any, leaves: list[dict]) -> bool:
    if (not isinstance(gap, dict) or gap.get('type') not in {'MISSING_SOURCE_CHOICE_STATE', 'SOURCE_CHOICE_NOT_YET_CAPTURED'}
            or not gap.get('candidate_id') or not gap.get('target') or not gap.get('branch_id')):
        return False
    for leaf in leaves:
        typed = leaf.get('dependency_resolution', {}).get('upstream_observed_fact', {})
        if (leaf.get('verdict') == 'FAIL' and leaf.get('model_dependency_failure') is True
                and typed.get('type') in {'NATIVE_CONTROL_EFFECTIVELY_DISABLED', 'NATIVE_OPTION_EFFECTIVELY_DISABLED'}
                and leaf.get('typed_blockage', {}).get('type') == typed['type']
                and typed.get('control_candidate_id') == leaf.get('candidate_id') == gap['candidate_id']
                and leaf.get('target') == gap['target'] and leaf.get('branch_id') == gap['branch_id']):
            return True
    return False


def _normalize_leaf(item: dict, path: str, light_judge: bool = False) -> None:
    state = item.get('verdict')
    if state not in VERDICTS:
        item.update(verdict='UNRESOLVED', reason='Invalid or absent verdict at ' + path)
    if item.get('verdict') in {'PASS', 'FAIL'} and not _refs(item) and not light_judge:
        item.update(verdict='UNRESOLVED', reason='Claim lacks an evidence reference at ' + path)
    if light_judge and (not isinstance(item.get('reason'), str) or not item['reason'].strip()):
        item.update(verdict='UNRESOLVED', reason='Light Judge result lacks a reason at ' + path)
    if state == 'NOT_APPLICABLE':
        applicability = item.get('applicability', {})
        if applicability.get('established') is not True or not _refs(applicability):
            item.update(verdict='UNRESOLVED', reason='Inapplicability lacks explicit evidence at ' + path)
    for index, member in enumerate(item.get('members', [])):
        _normalize_leaf(member, path + '/member:' + str(index), light_judge)
    if item.get('members'):
        member_states=[x['verdict'] for x in item['members']]
        # 1.1 may report a confirmed Evidence FAIL without identifying a member.
        # Its explicit summary and independent uncertainty must survive the rollup.
        if light_judge and item.get('judge_protocol') in {'light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}:
            member_states.append(item['verdict'])
        item['verdict'] = _combine(member_states)


def _resolved_judge_mirror(gap: dict, active: list[dict]) -> bool:
    """Recognize the duplicate member-UNRESOLVED row, never a state gap.

    The original Judge response stays unchanged. A typed, current-subject
    dependency may resolve precisely one member result, which was also listed
    in independent_unresolved. Sample sufficiency entries and other members
    remain separate unresolved evidence.
    """
    judge_leaves = [leaf for atom in active if atom.get('atom_id') == 'J1' for leaf in atom.get('members', [])]
    if _resolved_native_branch_gap(gap, judge_leaves):
        return True
    if (not isinstance(gap, dict) or gap.get('verdict') != 'UNRESOLVED'
            or not gap.get('candidate_id') or not gap.get('target')):
        return False
    for atom in active:
        if atom.get('atom_id') != 'J1':
            continue
        for leaf in atom.get('members', []):
            typed = leaf.get('dependency_resolution', {}).get('upstream_observed_fact', {})
            if (leaf.get('verdict') == 'FAIL' and leaf.get('model_dependency_failure') is True
                    and isinstance(typed, dict) and typed.get('type') == 'NO_HOVER_FEEDBACK'
                    and typed.get('candidate_id') == leaf.get('candidate_id') == gap['candidate_id']
                    and leaf.get('target') == gap['target']
                    and leaf.get('branch_id') == gap.get('branch_id')):
                return True
    return False


def _refresh(row: dict, declaration: dict) -> None:
    active = [a for a in row['atoms'] if not _superseded(a, row, declaration)]
    row['verdict'] = _combine([a['verdict'] for a in active])
    row['unresolved_details'] = [g for a in active for g in _leaf_gaps(a, a['atom_id'])]
    row['resolved_judge_mirrors'] = []
    for gap in row.get('judge_result', {}).get('independent_unresolved', []):
        if _resolved_judge_mirror(gap, active):
            row['resolved_judge_mirrors'].append(copy.deepcopy(gap))
        else:
            row['unresolved_details'].append({'path': 'Judge', 'reason': gap})
    # Explicit condition-level gaps are never erased by a FAIL in another atom.
    for gap in row.get('independent_unresolved', []):
        row['unresolved_details'].append({'path': 'condition', 'reason': gap})
    row['unresolved_atoms'] = sorted({a['atom_id'] for a in active if _leaf_gaps(a, a['atom_id'])})


def _endpoint(rows: dict[tuple[str, str], dict], endpoint: dict) -> tuple[dict, dict, dict] | None:
    row = rows.get((endpoint.get('requirement_id'), endpoint.get('condition_id')))
    if not row or not endpoint.get('atom_id'):
        return None
    atoms = [a for a in row['atoms'] if a['atom_id'] == endpoint['atom_id'] and not a.get('superseded_by')]
    if len(atoms) != 1:
        return None
    atom = atoms[0]
    leaves = atom.get('members') or [atom]
    if endpoint.get('member_id') is not None:
        leaves = [m for m in leaves if m.get('candidate_id', m.get('member_id')) == endpoint['member_id']]
    if endpoint.get('branch_id') is not None:
        leaves = [m for m in leaves if m.get('branch_id') == endpoint['branch_id']]
    if endpoint.get('sample_id') is not None:
        leaves = [m for m in leaves if m.get('sample_id') == endpoint['sample_id']]
    if len(leaves) != 1:
        return None
    return row, atom, leaves[0]


def _dependencies(rows: dict, declarations: dict, links: list[dict], subject: str | None) -> list[dict]:
    audit = []
    pending = []
    for index, link in enumerate(links):
        record = {'index': index, 'status': 'NOT_APPLIED', 'declaration': copy.deepcopy(link)}
        audit.append(record)
        if not subject or link.get('subject_sha256') != subject or link.get('confirmed') is not True or not link.get('reason') or not _refs(link):
            record['reason'] = 'Missing current-subject identity, explicit confirmation, causal reason or evidence.'
            continue
        upstream, downstream = _endpoint(rows, link.get('upstream', {})), _endpoint(rows, link.get('downstream', {}))
        if upstream is None or downstream is None:
            record['reason'] = 'Endpoints do not uniquely identify concrete atom/member/branch facts.'
            continue
        if upstream[2] is downstream[2]:
            record['reason'] = 'Self-dependency is not an independent causal observation.'
            continue
        pending.append((link, record, upstream, downstream))
    # Monotonic closure supports actual causal chains but cannot seed a cycle.
    for _ in range(len(pending) + 1):
        changed = False
        for link, record, upstream, downstream in pending:
            source, target = upstream[2], downstream[2]
            if record['status'] == 'APPLIED':
                continue
            if source['verdict'] != 'FAIL' or not _refs(source):
                record['reason'] = 'Concrete upstream failure is unconfirmed.'
                continue
            if target['verdict'] != 'UNRESOLVED':
                record['reason'] = 'Independently observed downstream verdict retained.'
                continue
            target['before_dependency_policy'] = copy.deepcopy(target)
            target.update(verdict='FAIL', reason=link['reason'], model_dependency_failure=True,
                          dependency_policy_version=POLICY_VERSION,
                          upstream=copy.deepcopy(link['upstream']),
                          evidence_refs=list(dict.fromkeys(_refs(source) + _refs(link))))
            if (isinstance(source.get('observed_fact'), dict) and source['observed_fact'].get('type')
                    and source['observed_fact'].get('candidate_id') == source.get('candidate_id') == target.get('candidate_id')
                    and bool(target.get('candidate_id'))):
                target['dependency_resolution'] = {
                    'upstream_observed_fact': copy.deepcopy(source['observed_fact']),
                    'subject_sha256': subject, 'binding_rule_id': link.get('binding_rule_id')}
            native = source.get('observed_fact', {})
            if (isinstance(native, dict) and native.get('type') in {'NATIVE_CONTROL_EFFECTIVELY_DISABLED', 'NATIVE_OPTION_EFFECTIVELY_DISABLED'}
                    and link.get('typed_cause') == native['type'] and target.get('typed_blockage', {}).get('type') == native['type']
                    and native.get('control_candidate_id') == target.get('candidate_id')
                    and target.get('typed_blockage', {}).get('source_choice') == target.get('branch_id')):
                target['dependency_resolution'] = {'upstream_observed_fact': copy.deepcopy(native),
                    'subject_sha256': subject, 'binding_rule_id': link.get('binding_rule_id')}
            row, atom, _ = downstream
            if atom.get('members'):
                atom['verdict'] = _combine([m['verdict'] for m in atom['members']])
                atom['evidence_refs'] = list(dict.fromkeys(ref for m in atom['members'] for ref in _refs(m)))
            _refresh(row, declarations[(row['requirement_id'], row['condition_id'])])
            record.update(status='APPLIED', reason='Confirmed model failure blocks precisely this declared downstream fact.')
            changed = True
        if not changed:
            break
    return audit


def aggregate(compiled: dict[str, Any], condition_rows: list[dict[str, Any]],
              gates: list[dict[str, Any]], publication: dict[str, Any] | None = None,
              dependencies: list[dict[str, Any]] | None = None,
              severities: dict[str, dict[str, Any]] | None = None,
              scoring_policy: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return a self-contained result without mutating any caller's evidence.

    `severities` maps evidence_id to a severity result {status, level, deduction,
    reason, [duplicate_of]}. `scoring_policy` is the central policy block; when
    absent the compiled rules' `scoring` is used.
    """
    publication = publication or {}
    problems: list[str] = []
    declarations = {(r['id'], c['id']): c for r in compiled.get('requirements', []) for c in r.get('conditions', [])}
    if len(declarations) != sum(len(r.get('conditions', [])) for r in compiled.get('requirements', [])):
        problems.append('Duplicate condition IDs in compiled rules.')
    req_ids = [r['id'] for r in compiled.get('requirements', [])]
    if len(req_ids) != len(set(req_ids)):
        problems.append('Duplicate Requirement IDs in compiled rules.')
    supplied = Counter((r.get('requirement_id'), r.get('condition_id')) for r in condition_rows)
    extra = set(supplied) - set(declarations)
    if extra:
        problems.append('Unexpected condition rows: ' + str(sorted(extra)))
    rows = {}
    for key, declaration in declarations.items():
        rid, cid = key
        evidence_id = rid + '.' + cid
        candidates = [r for r in condition_rows if (r.get('requirement_id'), r.get('condition_id')) == key]
        if len(candidates) != 1:
            row = {'evidence_id': evidence_id, 'requirement_id': rid, 'condition_id': cid,
                   'atoms': [], 'reason': 'Missing or duplicate condition result.'}
            problems.append(evidence_id + ': missing or duplicate condition result.')
        else:
            row = copy.deepcopy(candidates[0])
            if row.get('evidence_id') != evidence_id:
                problems.append(evidence_id + ': evidence identity mismatch.')
        row['mandatory'] = declaration.get('mandatory', True)
        if not isinstance(row.get('atoms'), list):
            row['atoms'] = []
        ids = [a.get('atom_id') for a in row['atoms']]
        expected = {a['id'] for a in declaration.get('assertions', [])}
        if declaration.get('judge') and declaration['judge'].get('mode') == 'mandatory':
            expected.add('J1')
        allowed = expected | ({'J1'} if declaration.get('judge') else set())
        for atom_id in set(ids) - allowed:
            problems.append(evidence_id + ': unexpected atom ' + str(atom_id))
        duplicates = {atom_id for atom_id in ids if ids.count(atom_id) > 1}
        if duplicates:
            problems.append(evidence_id + ': duplicate atom IDs.')
            row['atoms'] = [a for a in row['atoms'] if a.get('atom_id') not in duplicates]
        for atom_id in expected - {a.get('atom_id') for a in row['atoms']}:
            row['atoms'].append({'atom_id': atom_id, 'verdict': 'UNRESOLVED',
                                 'reason': 'Declared atom was not evaluated.', 'evidence_refs': []})
        if not row['atoms']:
            row['atoms'] = [{'atom_id': 'EVAL_EMPTY', 'verdict': 'UNRESOLVED',
                             'reason': 'No executable atom results; empty evidence is not PASS.', 'evidence_refs': []}]
        for atom in row['atoms']:
            light_judge=(atom.get('atom_id')=='J1' and atom.get('predicate')=='api_judge'
                         and atom.get('judge_protocol') in {'light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'}
                         and row.get('judge_result',{}).get('judge_protocol')==atom.get('judge_protocol'))
            _normalize_leaf(atom, evidence_id + '.' + str(atom.get('atom_id')), light_judge)
        _refresh(row, declaration)
        rows[key] = row
    dependency_audit = _dependencies(rows, declarations, dependencies or [], publication.get('subject_sha256'))
    requirements, unresolved = [], []
    for requirement in compiled.get('requirements', []):
        conditions = [rows[(requirement['id'], c['id'])] for c in requirement.get('conditions', [])]
        mandatory = [c for c in conditions if c['mandatory']]
        state = _combine([c['verdict'] for c in mandatory])
        gaps = [{'requirement_id': requirement['id'], 'evidence_id': c['evidence_id'], **g}
                for c in mandatory for g in c['unresolved_details']]
        if not mandatory:
            gaps.append({'requirement_id': requirement['id'], 'reason': 'No applicable mandatory conditions.'})
        elif state == 'UNRESOLVED' and not gaps:
            gaps.append({'requirement_id': requirement['id'], 'reason': 'Empty or wholly inapplicable evidence cannot establish PASS.'})
        unresolved.extend(gaps)
        requirements.append({'requirement_id': requirement['id'], 'dimension': requirement.get('dimension'),
                             'verdict': state, 'conditions': conditions, 'unresolved': gaps})
    scoring = scoring_policy if scoring_policy is not None else compiled.get('scoring', {})
    present = {r['dimension'] for r in requirements}
    problems.extend(_scoring_problems(scoring, present))
    expected_gates = {g['id'] for g in compiled.get('quality_gate', [])}
    gate_ids = [g.get('gate_id') for g in gates]
    missing_gates = expected_gates - set(gate_ids)
    if missing_gates or len(gate_ids) != len(set(gate_ids)):
        problems.append('Gate result set is missing or duplicate: ' + str(sorted(missing_gates)))
    gate_rows = copy.deepcopy(gates)
    attributed: dict[str, str] = {}
    # One direct fact, one deduction. Evidence is scored first: a direct fact
    # already deducted by an earlier Evidence makes a later one a duplicate (0).
    # Causal ancestry (DEC-029) never suppresses distinct upstream/downstream Evidence.
    evidence_scores, severity_gaps, counted = [], [], set()
    # Frozen ownership declarations can refer forward to the owning Evidence.
    # They concern a shared direct failure, never causal descendants (DEC-029).
    declared_duplicates = {}
    by_eid = {r['evidence_id']: r for r in rows.values()}
    for rule in compiled.get('fact_ownership', []):
        source = by_eid.get(rule.get('source'), {})
        owner = by_eid.get(rule.get('owner'), {})
        sj, oj = source.get('judge_result', {}), owner.get('judge_result', {})
        sm, om = set(sj.get('failed_members', [])), set(oj.get('failed_members', []))
        broken = lambda text: any(term in text.lower() for term in ('broken image', 'breakage', '破图'))
        if (rule.get('fact_kind') == 'broken_image' and source.get('verdict') == owner.get('verdict') == 'FAIL'
                and sm and sm <= om and broken(sj.get('reason', '')) and broken(oj.get('reason', ''))):
            declared_duplicates[source['evidence_id']] = owner['evidence_id']
    for requirement in requirements:
        subtotal = 0.0
        for condition in requirement['conditions']:
            if not condition['mandatory'] or condition['verdict'] != 'FAIL':
                continue
            eid = condition['evidence_id']
            facts = _direct_fail_facts(condition)
            grade = (severities or {}).get(eid) or {}
            record = {'evidence_id': eid, 'requirement_id': requirement['requirement_id'],
                      'dimension': requirement['dimension'], 'verdict': 'FAIL',
                      'severity_status': grade.get('status', 'UNRESOLVED'), 'level': grade.get('level'),
                      'deduction': None, 'reason': grade.get('reason'), 'duplicate_of': None, 'fact_ids': facts,
                      'model_dependency_failure': any(item.get('model_dependency_failure') for atom in condition['atoms']
                                                      for item in [atom] + atom.get('members', []))}
            if eid in declared_duplicates:
                record['duplicate_of'] = declared_duplicates[eid]
                record['attribution_reason'] = 'Frozen direct broken-image ownership; same confirmed failed members.'
            elif facts and all(f in attributed for f in facts):
                record['duplicate_of'] = attributed[facts[0]]
            elif grade.get('duplicate_of') in counted:
                record['duplicate_of'] = grade['duplicate_of']
            if record['duplicate_of']:
                record['deduction'] = 0.0
            elif _allowed_grade(grade):
                record['deduction'] = float(grade['deduction'])
                if grade.get('deduction_scale'):
                    record['deduction_scale'] = grade['deduction_scale']
                counted.add(eid)
                for fact_id in facts:
                    attributed.setdefault(fact_id, eid)
            else:
                severity_gaps.append({'requirement_id': requirement['requirement_id'], 'evidence_id': eid,
                                      'reason': 'FAIL without a validated severity; no deduction imputed.'})
                # The fact still belongs to this Evidence, so a Gate cannot deduct it again.
                for fact_id in facts:
                    attributed.setdefault(fact_id, eid)
            if record['deduction'] is not None:
                subtotal += record['deduction']
            evidence_scores.append(record)
        requirement['deduction_subtotal'] = subtotal
    unresolved.extend(severity_gaps)
    independent_gates = []
    gate_unresolved = []
    fatal = False
    for gate in gate_rows:
        gid = gate.get('gate_id')
        facts = gate.get('facts', [])
        if gate.get('verdict') not in {'PASS', 'FAIL', 'UNRESOLVED'}:
            gate['verdict'] = 'UNRESOLVED'
        if gate['verdict'] == 'FAIL' and (not facts or any(not f.get('fact_id') or not _refs(f) for f in facts)):
            gate['verdict'] = 'UNRESOLVED'
            gate.setdefault('unresolved', []).append('Gate failure lacks concrete fact identity/evidence.')
        if gate['verdict'] == 'UNRESOLVED' or gate.get('unresolved'):
            gate_unresolved.append({'gate_id': gid, 'reason': gate.get('unresolved') or gate.get('reason')})
        if gate.get('fatal'):
            if gid != 'G1':
                problems.append('Only G1 is configured as fatal.')
            elif gate['verdict'] == 'FAIL':
                fatal = True
            gate['penalty'] = 0
            continue
        duplicates = [{'fact_id': f['fact_id'], 'attributed_to': attributed[f['fact_id']]}
                      for f in facts if f.get('fact_id') in attributed] if gate['verdict'] == 'FAIL' else []
        remaining = [f for f in facts if f.get('fact_id') not in attributed] if gate['verdict'] == 'FAIL' else []
        gate['duplicate_attribution'] = duplicates
        gate['penalty'] = 2 if remaining else 0
        if remaining:
            independent_gates.append(gid)
        for fact in remaining:
            attributed[fact['fact_id']] = gid
    dimensions = {}
    for name in ('static', 'dynamic'):
        members = [r for r in requirements if r['dimension'] == name]
        records = [e for e in evidence_scores if e['dimension'] == name]
        deduction = round(sum(e['deduction'] for e in records if e['deduction'] is not None), 2)
        dimensions[name] = {'applicable': bool(members), 'requirement_count': len(members),
                            'evidence_count': sum(len(r['conditions']) for r in members),
                            'failed_evidence': len(records),
                            'ungraded_failed_evidence': sum(e['deduction'] is None for e in records),
                            'deduction': deduction,
                            'diagnostic_score': max(0.0, 10 - deduction) if members else None}
    if any(r['dimension'] not in dimensions for r in requirements):
        problems.append('Unknown Requirement dimension.')
    static, dynamic = dimensions['static'], dimensions['dynamic']
    if static['applicable'] and dynamic['applicable']:
        base = 0.5 * static['diagnostic_score'] + 0.5 * dynamic['diagnostic_score']
    elif static['applicable'] or dynamic['applicable']:
        base = static['diagnostic_score'] if static['applicable'] else dynamic['diagnostic_score']
    else:
        base = None
        problems.append('No applicable static or dynamic dimension.')
    penalty = 2 * len(independent_gates)
    diagnostic = 0 if fatal else max(0, base - penalty) if base is not None else None
    ready = (all(publication.get(key) is True for key in ('enabled', 'release_ready', 'identity_valid', 'environment_valid'))
             and publication.get('subject_kind') == 'model_output' and bool(publication.get('subject_sha256')))
    if fatal:
        # G1 terminates normal scoring. Missing downstream conditions are
        # expected, but release/subject/environment controls still apply.
        status = 'FATAL' if ready else 'PREPARATION_ONLY'
        formal = 0 if ready else None
    elif problems:
        status, formal = 'BLOCKED', None
    elif unresolved or gate_unresolved:
        status, formal = 'PARTIAL', None
    elif not ready:
        status, formal = 'PREPARATION_ONLY', None
    else:
        status, formal = 'COMPLETE', diagnostic
    return {'contract_version': 'runtime-score-result/2.0', 'case_id': compiled.get('case_id'),
            'scoring_version': SCORING_VERSION, 'dependency_policy_version': POLICY_VERSION,
            'publication_status': status, 'formal_score': formal, 'formal_final_score': formal,
            'evidence_scores': evidence_scores, 'requirements': requirements, 'gates': gate_rows,
            'attribution': {'independent_gate_ids': independent_gates, 'fact_owners': attributed,
                            'dependencies': dependency_audit, 'root_cause_deduplication': False},
            'diagnostics': {'dimensions': dimensions, 'base_score': base, 'gate_penalty': penalty,
                            'final_score': diagnostic, 'failed_evidence': len(evidence_scores),
                            'ungraded_failed_evidence': len(severity_gaps),
                            'condition_coverage': sum(c['verdict'] in {'PASS', 'FAIL'} and not c['unresolved_details'] for c in rows.values()) / len(rows) if rows else None},
            'unresolved': unresolved + gate_unresolved, 'validation_errors': problems,
            'publication_checks': {**publication, 'ready': bool(ready), 'fatal_gate': fatal},
            'formula': (('D=max(0,10-sum(in-band deduction of failed Evidence: light 0.25-0.75/medium 0.75-1.25/severe 1.25-1.75)); '
                         if any(e.get('deduction_scale') == CONTINUOUS_SCALE for e in evidence_scores) else
                         'D=max(0,10-sum(severity of failed Evidence: light 0.5/medium 1/severe 1.5)); ')
                        + 'Base=0.5*D1+0.5*D2 (single dimension: 100%); Final=max(0,Base-2*independent ordinary gates); G1 fatal=0')}
