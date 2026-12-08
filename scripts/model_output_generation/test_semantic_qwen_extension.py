"""Mock-only extension tests. No credentials or network calls."""
import copy
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from . import semantic_generation as sg
from . import semantic_qwen_extension as ext
from . import test_semantic_generation as fixtures


class SemanticQwenExtensionTests(unittest.TestCase):
    def setUp(self):
        registration = patch.dict(sg.PROFILES, ext.CORE_PROFILES, clear=True)
        registration.start(); self.addCleanup(registration.stop)
        self.fixture = fixtures.SemanticGenerationTests()
        self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
        self.path = self.fixture.root / 'generation/qwen.json'

    def freeze(self):
        f = self.fixture
        return ext.freeze(f.root, f.case, f.manual, f.template, f.contract, f.policy, self.path)

    def client(self, fenced=False):
        client = self.fixture.client()
        client.settings.model_name = ext.MODEL
        response = client.complete_with_usage()
        response.model = ext.MODEL
        if fenced:
            response.content = '```html\n' + response.content + '\n```'
        response.raw_response = json.dumps({'id': response.response_id, 'model': response.model,
            'created': response.created, 'usage': response.usage,
            'choices': [{'finish_reason': 'stop', 'message': {'content': response.content}}]})
        return client

    def test_registration_is_additive_and_conflicts_are_rejected(self):
        ext.register(); ext.register()
        self.assertEqual({key: sg.PROFILES[key] for key in ext.CORE_PROFILES}, ext.CORE_PROFILES)
        self.assertEqual(sg.PROFILES[ext.MODEL], ext.MODULE)
        sg.PROFILES[ext.MODEL] = 'another_module'
        with self.assertRaisesRegex(ValueError, 'another module'):
            ext.register()
        sg.PROFILES[ext.MODEL] = ext.MODULE
        sg.PROFILES['kimi-k3'] = 'another_module'
        with self.assertRaisesRegex(ValueError, 'original profile'):
            ext.register()

    def test_old_freeze_survives_and_assembly_cannot_be_executed(self):
        old = self.fixture.freeze()
        old_ref = sg.ref(self.fixture.freeze_path)
        final = self.freeze()
        self.assertEqual(sg.validate_freeze(self.fixture.freeze_path), old)
        self.assertEqual(sg.ref(self.fixture.freeze_path), old_ref)
        self.assertEqual(ext.validate_freeze(self.path), final)
        base = sg.checked(final['profile_extension']['assembly'])
        self.assertFalse(sg.read(base)['execution_allowed'])
        with self.assertRaises((KeyError, ValueError)):
            sg.validate_freeze(base)
        with self.assertRaisesRegex(ValueError, 'immutable'):
            self.freeze()

    def test_missing_extension_source_is_rejected_before_client(self):
        self.freeze()
        changed = sg.read(self.path)
        del changed['generator_sources'][ext.SELF.name]
        changed.pop('semantic_bundle_id'); changed['semantic_bundle_id'] = sg.digest(changed)
        invalid = self.path.with_name('invalid.json'); sg.write(invalid, changed)
        with patch.object(sg, 'configured_client', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'explicit Qwen extension'):
                ext.generate(invalid, execute=True)

    def test_dry_run_and_known_original_output_preservation(self):
        frozen = self.freeze()
        self.assertEqual(frozen['profile_extension']['round_budget_cap_cny'], '35')
        self.assertEqual(frozen['profile_extension']['credential_profile'], 'scripts/.env.qwen')
        with patch.object(sg, 'configured_client', side_effect=AssertionError):
            preview = ext.generate(self.path)
        self.assertEqual(preview['max_tokens'], 32768)
        self.assertEqual(preview['status'], 'DRY_RUN')
        client = self.client()
        result = ext.generate(self.path, execute=True, client=client)
        self.assertEqual(result['status'], 'COMPLETE')
        receipt = sg.read(result['receipt_path'])
        self.assertEqual(sg.checked(receipt['sources']['output']).read_bytes(),
                         client.complete_with_usage().content.encode('utf-8'))

    def test_fenced_stopped_raw_response_can_bind_via_explicit_registration(self):
        frozen = self.freeze(); client = self.client(fenced=True)
        result = ext.generate(self.path, execute=True, client=client)
        self.assertEqual(result['status'], 'INCOMPLETE_OUTPUT')
        f = self.fixture
        prep = f.case / 'evaluation_preparation/v3'
        sg.write(prep / 'evidence_spec.json', {'manual_path': 'rules_drafts/manual_v3/eval_rules.json'})
        release = {'case_id': 'case-213', 'bundle_id': 'later-executor', 'frozen_at': sg.now(),
                   'paths': {'case': f.case.relative_to(sg.ROOT).as_posix(),
                             'preparation': prep.relative_to(sg.ROOT).as_posix()},
                   'files': {v['path']: v['sha256'] for v in frozen['sources'].values()}}
        fixtures.bind_test_policy(release, prep, f.policy)
        del sg.PROFILES[ext.MODEL]
        with patch('scripts.eval_rules_generation.runtime.release.validate', return_value=release):
            manifest = ext.bind(f.root / 'release.json', result['receipt_path'], f.root / 'subject.json')
        self.assertEqual(manifest['generation_provenance']['raw_gate_intake']['original_receipt_status'], 'INCOMPLETE_OUTPUT')
        self.assertEqual(sg.read(result['receipt_path'])['status'], 'INCOMPLETE_OUTPUT')
        del sg.PROFILES[ext.MODEL]
        ext.register_for_manifest(f.root / 'subject.json')
        self.assertEqual(sg.PROFILES[ext.MODEL], ext.MODULE)

    def test_import_and_registration_do_not_load_credentials(self):
        result = subprocess.run([sys.executable, '-B', '-c',
            'from scripts.model_output_generation.semantic_qwen_extension import register; '
            'register(); import sys; assert "common.llm_client" not in sys.modules'],
            cwd=sg.ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_minimax_freeze_and_adapter_remain_compatible(self):
        from . import semantic_profile_extension as previous
        f = self.fixture
        original_code = sg.ref(previous.SELF)
        previous_path = f.root / 'generation/old_minimax.json'
        original = previous.freeze(f.root, f.case, f.manual, f.template, f.contract, f.policy, previous_path)
        original_ref = sg.ref(previous_path)
        self.freeze()
        self.assertEqual(previous.validate_freeze(previous_path), original)
        self.assertEqual(sg.ref(previous_path), original_ref)
        self.assertEqual(sg.ref(previous.SELF), original_code)


if __name__ == '__main__':
    unittest.main()
