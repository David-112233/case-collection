"""Consume the bounded API Erase-absence certificate; never infer absence.

This adapter is intentionally limited to the original case-116 conditions.
The drawing precondition is assessed from recorded drawing states separately.
"""
from __future__ import annotations
import copy
from pathlib import Path
from ..common import read, sha

DIRECT = 'SR-05.C1'
BLOCKED = {
    'SR-05.C2': 'The required Erase button is API-confirmed absent, so its specified button appearance cannot exist.',
    'DR-03.C2': 'The required Erase control is API-confirmed absent, preventing the explicitly required press-and-hold clearing operation.',
    'DR-03.C3': 'The required Erase control is API-confirmed absent, preventing the explicitly required whole-drawing clearing operation.',
}


def load_certificate(path, packet, capture):
    path, capture = Path(path).resolve(), Path(capture).resolve()
    cert = read(path); answer = cert.get('answer', {})
    if (cert.get('contract_version') != 'case116-erase-presence/1.0'
            or cert.get('actor') != 'api_validated_by_program'
            or cert.get('subject') != packet['subject']
            or packet['subject'].get('case_id') != 'case-116'
            or Path(cert.get('capture_directory', '')).resolve() != capture
            or cert.get('packet_sha256') != sha(capture/'evidence_packet.json')
            or cert.get('plan_sha256') != packet['plan_sha256']):
        raise ValueError('Absence certificate identity/source mismatch')
    checks = ('full_device_visible','dom_inventory_complete','author_stylesheets_complete',
              'pseudo_hidden_alternatives_considered','no_unexamined_plausible_entry')
    if (answer.get('status') != 'ABSENT_CONFIRMED' or answer.get('scope_sufficient') is not True
            or any(answer.get('scope_checks', {}).get(k) is not True for k in checks)
            or answer.get('candidate_ids') or answer.get('fact', {}).get('evidence_id') != DIRECT
            or answer['fact'].get('finding') != 'required_erase_entry_absent'):
        raise ValueError('Absence certificate lacks complete API-confirmed scope')
    assets = {a['asset_id']: a for a in packet['assets']}
    refs = [r for r in answer['fact']['evidence_refs'] if r.startswith('asset:')]
    if not refs or any(r[6:] not in assets for r in refs):
        raise ValueError('Absence certificate lacks current packet image references')
    for ref in refs:
        asset = assets[ref[6:]]
        if sha(capture/asset['path']) != asset['sha256']:
            raise ValueError('Absence certificate image changed')
    return {**cert, 'certificate_path': str(path), 'certificate_sha256': sha(path), 'actual_image_refs': refs}


def apply(rows, cert, apply_result):
    result = copy.deepcopy(rows)
    for row in result:
        eid = row['evidence_id']
        if eid != DIRECT and eid not in BLOCKED:
            continue
        if len(row['atoms']) != 1 or row['atoms'][0]['atom_id'] != 'J1':
            raise ValueError('Unexpected condition decomposition for finite absence adapter')
        reason = cert['answer']['fact']['reason'] if eid == DIRECT else BLOCKED[eid]
        answer = {'evidence_id': eid, 'verdict': 'FAIL', 'reason': reason, 'coverage': [],
            'findings': [{'kind': 'violation', 'reason': reason, 'evidence_refs': cert['actual_image_refs']}],
            'independent_unresolved': [], 'absence_certificate': {
                'path': cert['certificate_path'], 'sha256': cert['certificate_sha256'],
                'answer': cert['answer'], 'subject': cert['subject']}}
        before = copy.deepcopy(row)
        row.update(apply_result(row, answer)); row['judge_required'] = False
        atom = next(a for a in row['atoms'] if a['atom_id'] == 'J1')
        atom['observed_fact'] = {'type': 'API_CONFIRMED_REQUIRED_ERASE_ABSENT',
                                 'certificate_sha256': cert['certificate_sha256']}
        if eid in BLOCKED:
            atom.update(model_dependency_failure=True, dependency_policy_version='model-dependency-fail/1.0',
                upstream={'requirement_id':'SR-05','condition_id':'C1','atom_id':'J1'},
                before_dependency_policy=before,
                dependency_resolution={'subject_sha256': cert['subject']['output_sha256'],
                    'binding_rule_id':'case116-confirmed-erase-absence',
                    'upstream_observed_fact': atom['observed_fact']})
    return result


def drawing_precondition(bounded, plan, packet, capture):
    """Use existing before/left/accumulated observations, not missing Erase states."""
    conditions = {c['evidence_id']: c for c in plan['conditions']}
    original = conditions['DR-03.C1']
    if original['source_check'] != '清除前已在多个分散格点确认可保留的绘制痕迹':
        raise ValueError('Drawing precondition source changed')
    donor = conditions['DR-02.C1']
    envelope = bounded(plan, packet, 'DR-02.C1', capture)
    envelope = {**envelope, 'evidence_id':'DR-03.C1',
                'criterion':copy.deepcopy(original['judge_request_plan']),
                'source_fields':{k:packet['input_fields'][k] for k in original['source_fields']}}
    condition = copy.deepcopy(original)
    condition.update(required_states=donor['required_states'], targets=donor['targets'], context_targets=donor['context_targets'])
    return envelope, condition
