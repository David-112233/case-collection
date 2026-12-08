"""Narrow case213 correction of two stale execution metadata fields.

This is not a general policy-equivalence mechanism. Only the two exact policy
byte digests audited for this round are eligible; every other field is equal.
"""
from __future__ import annotations
import copy
import json
from pathlib import Path

from .common import ROOT, read, sha, fingerprint
from ..preparation.policy import resolve_policy

SELF = Path(__file__).resolve()
CONTRACT = 'case213-policy-metadata-compatibility/1.0'
SOURCE_SHA256 = '1ead3dd6fd8840a0397b36baa5784d0dda84c98a0f2aa7d380dcbcd3f804ca8d'
EXECUTION_SHA256 = '8ba62696b1f1de0586896a079fcb667e0dc061b05f4bbd7884b855eaff8116b3'


def ref(path):
    path = Path(path).resolve()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def checked(record):
    if not isinstance(record, dict) or set(record) != {'path', 'sha256'}:
        raise ValueError('policy compatibility needs an exact path/hash reference')
    path = (ROOT / record['path']).resolve()
    path.relative_to(ROOT)
    if ref(path) != record:
        raise ValueError('policy compatibility source changed')
    return path


def bound(release, record):
    path = checked(record)
    if release['files'].get(record['path']) != record['sha256']:
        raise ValueError('policy compatibility artifact is not bound by this release')
    return path


def semantic_comparison(source_path, execution_path):
    source, execution = read(source_path), read(execution_path)
    if sha(source_path) != SOURCE_SHA256 or sha(execution_path) != EXECUTION_SHA256:
        raise ValueError('only the two explicitly audited policy digests are compatible')
    if (source.get('implementation_status', {}).get('status') != 'PREPARATION_REQUIRED'
            or execution.get('implementation_status', {}).get('status') != 'IMPLEMENTED_DIRECTED_TESTS_PASSED'
            or source['environment']['host_platform'] != 'Windows-11-10.0.26200-SP0'
            or execution['environment']['host_platform'] != 'Windows-11-10.0.26300-SP0'):
        raise ValueError('audited execution metadata values differ')
    changes = [
        {'path': '/implementation_status', 'source': source['implementation_status'],
         'execution': execution['implementation_status']},
        {'path': '/environment/host_platform', 'source': source['environment']['host_platform'],
         'execution': execution['environment']['host_platform']}]
    left, right = copy.deepcopy(source), copy.deepcopy(execution)
    for value in (left, right):
        del value['implementation_status']
        del value['environment']['host_platform']
    if left != right:
        raise ValueError('policy semantics differ outside the two exact metadata corrections')
    return changes, fingerprint(left)


def create_proof(source_path, execution_path, out):
    changes, semantic_sha = semantic_comparison(source_path, execution_path)
    proof = {'contract_version': CONTRACT, 'case_id': 'case-213',
             'source_policy': ref(source_path), 'execution_policy': ref(execution_path),
             'checker': ref(SELF), 'allowed_changes': changes,
             'semantic_policy_sha256': semantic_sha,
             'boundary': 'The generation freeze retained stale implementation_status and a mistaken host build 26200. Execution uses the tested 26300 policy. All remaining policy fields, including scoring/gates, JS, network, fonts/images and viewport settings, are identical. Actual environment preflight and GT validation remain mandatory; no generation artifact is rewritten.'}
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as stream:
        json.dump(proof, stream, ensure_ascii=False, indent=2); stream.write('\n')
    return proof


def actual_execution_policy(release):
    config_path = ROOT / release['paths']['preparation'] / 'evaluation_config.json'
    bound(release, ref(config_path))
    selected = ref(resolve_policy(read(config_path), ROOT))
    declared = release.get('policy_ref', {})
    if selected != {key: declared.get(key) for key in ('path', 'sha256')}:
        raise ValueError('release policy_ref differs from the actual selected execution policy')
    bound(release, selected)
    return selected


def validate_binding(release, frozen, admission=None):
    source = frozen['sources']['evaluation_policy']
    execution = actual_execution_policy(release)
    bound(release, source)
    if source == execution:
        if admission is not None:
            raise ValueError('same-policy provenance must not claim an unnecessary compatibility exception')
        return
    if not isinstance(admission, dict) or set(admission) != {
            'contract_version', 'source_policy', 'execution_policy', 'proof', 'checker'}:
        raise ValueError('different generation/execution policies require an explicit compatibility admission')
    if (admission['contract_version'] != CONTRACT or release['case_id'] != 'case-213'
            or admission['source_policy'] != source or admission['execution_policy'] != execution
            or admission['checker'] != ref(SELF)):
        raise ValueError('compatibility admission does not match this subject and actual execution policy')
    bound(release, admission['checker'])
    proof = read(bound(release, admission['proof']))
    if (proof.get('contract_version') != CONTRACT or proof.get('case_id') != release['case_id']
            or proof.get('source_policy') != source or proof.get('execution_policy') != execution
            or proof.get('checker') != admission['checker']):
        raise ValueError('compatibility proof identity mismatch')
    changes, semantic_sha = semantic_comparison(checked(source), checked(execution))
    if proof.get('allowed_changes') != changes or proof.get('semantic_policy_sha256') != semantic_sha:
        raise ValueError('compatibility proof does not reproduce the exact metadata-only comparison')


def admission_for(release, frozen, proof_path):
    admission = {'contract_version': CONTRACT, 'source_policy': frozen['sources']['evaluation_policy'],
                 'execution_policy': actual_execution_policy(release), 'proof': ref(proof_path), 'checker': ref(SELF)}
    validate_binding(release, frozen, admission)
    return admission
