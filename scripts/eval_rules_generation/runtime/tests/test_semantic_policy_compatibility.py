"""Exact policy metadata correction tests; no API or original-output edits."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.model_output_generation import semantic_generation as sg
from scripts.model_output_generation import test_semantic_generation as fixtures
from scripts.eval_rules_generation.runtime import semantic_policy_compatibility as compat
from scripts.eval_rules_generation.runtime import provenance

POLICY_DIR = sg.ROOT / 'evaluations/R02_20261117_static-v3/config'


class PolicyCompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='.policy-compat-test-', dir=sg.ROOT)
        self.addCleanup(self.temp.cleanup); self.root = Path(self.temp.name)
        self.source = self.root / 'source.json'; self.execution = self.root / 'execution.json'
        self.source.write_bytes((POLICY_DIR / 'evaluation_policy.json').read_bytes())
        self.execution.write_bytes((POLICY_DIR / 'evaluation_policy_runtime.json').read_bytes())
        self.proof = self.root / 'proof.json'
        compat.create_proof(self.source, self.execution, self.proof)
        self.prep = self.root / 'preparation'; self.prep.mkdir()
        self.config = self.prep / 'evaluation_config.json'
        sg.write(self.config, {'policy_path': sg.ref(self.execution)['path'], 'policy_id': sg.read(self.execution)['policy_id']})
        self.release = {'case_id': 'case-213', 'paths': {'preparation': self.prep.relative_to(sg.ROOT).as_posix()},
                        'policy_ref': {**sg.ref(self.execution), 'policy_id': sg.read(self.execution)['policy_id']},
                        'files': {sg.ref(p)['path']: sg.ref(p)['sha256'] for p in
                                  (self.source, self.execution, self.proof, self.config, compat.SELF)}}
        self.frozen = {'sources': {'evaluation_policy': sg.ref(self.source)}}

    def test_exact_audited_metadata_pair_passes_with_explicit_admission(self):
        admission = compat.admission_for(self.release, self.frozen, self.proof)
        compat.validate_binding(self.release, self.frozen, admission)
        self.assertEqual(set(admission), {'contract_version', 'source_policy', 'execution_policy', 'proof', 'checker'})
        self.assertEqual([r['path'] for r in sg.read(self.proof)['allowed_changes']],
                         ['/implementation_status', '/environment/host_platform'])

    def test_same_policy_needs_no_exception_and_mismatch_without_proof_fails(self):
        same = {'sources': {'evaluation_policy': sg.ref(self.execution)}}
        compat.validate_binding(self.release, same)
        with self.assertRaisesRegex(ValueError, 'explicit compatibility'):
            compat.validate_binding(self.release, self.frozen)

    def test_js_network_scoring_and_other_metadata_changes_are_not_ignored(self):
        variants = []
        original = sg.read(self.execution)
        for mutate in [lambda d: d['output_contract']['javascript'].update(allowed=False),
                       lambda d: d['output_contract']['resources'].update(external_fonts=False),
                       lambda d: d.update(scoring_policy='another-formula'),
                       lambda d: d['implementation_status'].update(reason='new unreviewed metadata'),
                       lambda d: d['environment'].update(host_platform='Windows-11-10.0.99999-SP0')]:
            changed = copy.deepcopy(original); mutate(changed); variants.append(changed)
        for index, changed in enumerate(variants):
            destination = self.root / f'changed_{index}.json'; sg.write(destination, changed)
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'audited policy digests'):
                compat.semantic_comparison(self.source, destination)

    def test_actual_execution_config_cannot_point_to_a_third_policy(self):
        admission = compat.admission_for(self.release, self.frozen, self.proof)
        third = self.root / 'third.json'; third.write_bytes(self.execution.read_bytes())
        changed_config = {'policy_path': sg.ref(third)['path'], 'policy_id': sg.read(third)['policy_id']}
        sg.write(self.config, changed_config, replace=True)
        self.release['files'][sg.ref(self.config)['path']] = sg.ref(self.config)['sha256']
        self.release['files'][sg.ref(third)['path']] = sg.ref(third)['sha256']
        with self.assertRaisesRegex(ValueError, 'actual selected execution policy'):
            compat.validate_binding(self.release, self.frozen, admission)
        self.release['policy_ref'] = {**sg.ref(third), 'policy_id': sg.read(third)['policy_id']}
        with self.assertRaisesRegex(ValueError, 'actual execution policy'):
            compat.validate_binding(self.release, self.frozen, admission)

    def test_proof_checker_and_both_policy_refs_must_be_release_bound(self):
        admission = compat.admission_for(self.release, self.frozen, self.proof)
        for name in ('proof', 'checker', 'source_policy', 'execution_policy'):
            release = copy.deepcopy(self.release)
            del release['files'][admission[name]['path']]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'not bound'):
                compat.validate_binding(release, self.frozen, admission)

    def test_forged_proof_digest_or_allowed_changes_are_rejected(self):
        admission = compat.admission_for(self.release, self.frozen, self.proof)
        for key, value in [('semantic_policy_sha256', '0' * 64), ('allowed_changes', [])]:
            proof = sg.read(self.proof); proof[key] = value
            target = self.root / (key + '.json'); sg.write(target, proof)
            modified = {**admission, 'proof': sg.ref(target)}
            release = copy.deepcopy(self.release)
            release['files'][sg.ref(target)['path']] = sg.ref(target)['sha256']
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'exact metadata-only comparison'):
                compat.validate_binding(release, self.frozen, modified)

    def test_new_subject_manifest_binds_proof_without_changing_originals(self):
        fixture = fixtures.SemanticGenerationTests(); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        fixture.policy.write_bytes(self.source.read_bytes())
        frozen = fixture.freeze()
        result = sg.generate(fixture.freeze_path, 'kimi-k3', client=fixture.client(), execute=True)
        receipt_path = Path(result['receipt_path']); receipt = sg.read(receipt_path)
        originals = [fixture.freeze_path, receipt_path, sg.checked(receipt['sources']['output'])]
        original_refs = [sg.ref(path) for path in originals]
        prep = fixture.case / 'evaluation_preparation/v3'; prep.mkdir(parents=True)
        sg.write(prep / 'evidence_spec.json', {'manual_path': 'rules_drafts/manual_v3/eval_rules.json'})
        execution = fixture.root / 'execution.json'; execution.write_bytes(self.execution.read_bytes())
        config = prep / 'evaluation_config.json'
        sg.write(config, {'policy_path': sg.ref(execution)['path'], 'policy_id': sg.read(execution)['policy_id']})
        proof = fixture.root / 'compatibility.json'; compat.create_proof(fixture.policy, execution, proof)
        release = {'case_id': 'case-213', 'bundle_id': 'new-release', 'frozen_at': sg.now(),
                   'paths': {'case': fixture.case.relative_to(sg.ROOT).as_posix(),
                             'preparation': prep.relative_to(sg.ROOT).as_posix()},
                   'policy_ref': {**sg.ref(execution), 'policy_id': sg.read(execution)['policy_id']},
                   'files': {v['path']: v['sha256'] for v in frozen['sources'].values()}}
        for path in (execution, config, proof, compat.SELF):
            release['files'][sg.ref(path)['path']] = sg.ref(path)['sha256']
        with patch('scripts.eval_rules_generation.runtime.release.validate', return_value=release):
            manifest = provenance.bind_semantic(fixture.root / 'release.json', receipt_path,
                                               fixture.root / 'subject.json', policy_compatibility=proof)
        self.assertIn('policy_compatibility', manifest['generation_provenance'])
        provenance.validate_semantic(release, fixture.case, manifest)
        self.assertEqual([sg.ref(path) for path in originals], original_refs)


if __name__ == '__main__':
    unittest.main()
