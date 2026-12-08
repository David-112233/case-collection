"""Offline tests: no credentials, browser, or API calls."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.model_output_generation import semantic_generation as sg
from scripts.eval_rules_generation.runtime import provenance


def bind_test_policy(release, preparation, policy):
    """Mock releases still declare and hash-bind their real execution config."""
    config = preparation / 'evaluation_config.json'
    sg.write(config, {'policy_path': sg.ref(policy)['path'], 'policy_id': 'test-policy'})
    release['policy_ref'] = {**sg.ref(policy), 'policy_id': 'test-policy'}
    release['files'][sg.ref(config)['path']] = sg.ref(config)['sha256']


class SemanticGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='.semantic-test-', dir=sg.ROOT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.case = self.root / 'cases/case-213-T1'
        self.case.mkdir(parents=True)
        self.input = self.case / 'input.json'
        sg.write(self.input, {'business_background': 'Demo', 'functional_requirements': ['A'],
                             'layout_constraints': ['B'], 'motion_constraints': [], 'forbidden': []})
        self.manual = self.case / 'rules_drafts/manual_v3/eval_rules.json'
        sg.write(self.manual, {'requirements': []})
        (self.case / 'ground_truth.html').write_text('<html></html>', encoding='utf-8')
        self.template = self.root / 'prompt.txt'
        self.template.write_text('Business: {business_background}', encoding='utf-8')
        self.contract = self.root / 'output_contract.json'; sg.write(self.contract, {'version': '2.0'})
        self.policy = self.root / 'evaluation_policy.json'; sg.write(self.policy, {'version': '2.0', 'policy_id': 'test-policy'})
        self.freeze_path = self.root / 'generation/semantic_freeze.json'

    def freeze(self):
        return sg.freeze(self.root, self.case, self.manual, self.template, self.contract,
                         self.policy, self.freeze_path)

    def client(self, usage=None, error=False, finish='stop'):
        content = '<!doctype html>\r\n<html><body>原创</body></html>'
        result = SimpleNamespace(content=content, model='kimi-k3', created=1794900000,
                    response_id='fake-response', finish_reason=finish,
                    usage=usage if usage is not None else {'prompt_tokens': 100, 'completion_tokens': 100},
                    raw_response=json.dumps({'id': 'fake-response', 'model': 'kimi-k3',
                                             'choices': [{'message': {'content': content}}]}),
                    request_id='fake-request', request_parameters={'max_tokens': 24576})
        def complete(*args, **kwargs):
            if error:
                raise RuntimeError('do not serialize this exception detail')
            return result
        return SimpleNamespace(settings=SimpleNamespace(model_name='kimi-k3', max_retries=0),
                               complete_with_usage=complete)

    def test_import_profiles_does_not_load_credentials(self):
        result = subprocess.run([sys.executable, '-B', '-c',
            'from scripts.model_output_generation.semantic_generation import profile; '
            'profile("kimi-k3"); profile("glm-5.3"); profile("deepseek-v4-pro-0813"); '
            'import sys; assert "common.llm_client" not in sys.modules'],
            cwd=sg.ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_freeze_and_dry_run_never_need_client(self):
        frozen = self.freeze()
        self.assertEqual(frozen['generation_cap_cny'], '7')
        with patch.object(sg, 'configured_client', side_effect=AssertionError):
            for model in sg.PROFILES:
                preview = sg.generate(self.freeze_path, model)
                self.assertEqual(preview['status'], 'DRY_RUN')
        self.assertEqual(sg.validate_freeze(self.freeze_path), frozen)

    def test_source_drift_prevents_request(self):
        self.freeze(); self.input.write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'source hash mismatch'):
            sg.generate(self.freeze_path, 'kimi-k3', client=self.client(), execute=True)

    def test_raw_html_usage_and_receipt_preserved(self):
        self.freeze(); client = self.client()
        result = sg.generate(self.freeze_path, 'kimi-k3', client=client, execute=True)
        self.assertEqual(result['status'], 'COMPLETE')
        receipt = sg.read(result['receipt_path'])
        output = sg.checked(receipt['sources']['output'])
        self.assertEqual(output.read_bytes(), client.complete_with_usage().content.encode('utf-8'))
        self.assertIn('cost_cny', result)
        with self.assertRaisesRegex(ValueError, 'completed original'):
            sg.generate(self.freeze_path, 'kimi-k3', client=client, execute=True)

    def test_unknown_usage_keeps_reservation(self):
        self.freeze()
        result = sg.generate(self.freeze_path, 'kimi-k3', client=self.client(usage={}), execute=True)
        self.assertEqual(result['status'], 'RESPONSE_USAGE_UNKNOWN')
        self.assertNotIn('cost_cny', result)
        with self.assertRaisesRegex(ValueError, 'budget exhausted'):
            sg.generate(self.freeze_path, 'kimi-k3', client=self.client(), execute=True)

    def test_failed_call_keeps_reservation_and_sanitizes_error(self):
        self.freeze()
        result = sg.generate(self.freeze_path, 'kimi-k3', client=self.client(error=True), execute=True)
        self.assertEqual(result['status'], 'FAILED_USAGE_UNKNOWN')
        self.assertNotIn('do not serialize', json.dumps(result))
        with self.assertRaisesRegex(ValueError, 'budget exhausted'):
            sg.generate(self.freeze_path, 'kimi-k3', client=self.client(), execute=True)

    def test_incomplete_output_keeps_actual_cost(self):
        self.freeze()
        result = sg.generate(self.freeze_path, 'kimi-k3', client=self.client(finish='length'), execute=True)
        self.assertEqual(result['status'], 'INCOMPLETE_OUTPUT')
        self.assertIn('cost_cny', result)

    def test_sdk_retries_rejected(self):
        self.freeze(); client = self.client(); client.settings.max_retries = 3
        with self.assertRaisesRegex(ValueError, 'retry policy'):
            sg.generate(self.freeze_path, 'kimi-k3', client=client, execute=True)

    def test_cap_too_small_rejected_before_generation(self):
        with self.assertRaisesRegex(ValueError, 'exceeds fixed allocation'):
            sg.freeze(self.root, self.case, self.manual, self.template, self.contract,
                      self.policy, self.freeze_path,
                      plan={'kimi-k3': {'cap_cny': '1', 'max_tokens': 24576}})
        self.assertFalse(self.freeze_path.exists())

    def test_source_drift_during_call_records_cost_but_blocks_selection(self):
        self.freeze(); client = self.client(); original = client.complete_with_usage
        def drift(*args, **kwargs):
            self.input.write_text('{}', encoding='utf-8')
            return original()
        client.complete_with_usage = drift
        result = sg.generate(self.freeze_path, 'kimi-k3', client=client, execute=True)
        self.assertEqual(result['status'], 'SOURCE_DRIFT')
        self.assertIn('cost_cny', result)

    def test_missing_wire_response_cannot_be_selected(self):
        self.freeze(); client = self.client(); client.complete_with_usage().raw_response = None
        result = sg.generate(self.freeze_path, 'kimi-k3', client=client, execute=True)
        self.assertEqual(result['status'], 'RAW_RESPONSE_UNVERIFIED')

    def test_semantic_binding_and_tamper_rejection(self):
        frozen = self.freeze()
        result = sg.generate(self.freeze_path, 'kimi-k3', client=self.client(), execute=True)
        prep = self.case / 'evaluation_preparation/v3'
        sg.write(prep / 'evidence_spec.json', {'manual_path': 'rules_drafts/manual_v3/eval_rules.json'})
        release = {'case_id': 'case-213', 'bundle_id': 'later-executor', 'frozen_at': sg.now(),
                   'paths': {'case': self.case.relative_to(sg.ROOT).as_posix(),
                             'preparation': prep.relative_to(sg.ROOT).as_posix()},
                   'files': {v['path']: v['sha256'] for v in frozen['sources'].values()}}
        bind_test_policy(release, prep, self.policy)
        with patch('scripts.eval_rules_generation.runtime.release.validate', return_value=release):
            manifest = provenance.bind_semantic(self.root / 'release.json', result['receipt_path'], self.root / 'subject.json')
        self.assertNotIn('rules_bundle_id', manifest)
        provenance.validate_existing(release, self.case, manifest)
        tampered = copy.deepcopy(manifest); tampered['model_id'] = 'glm-5.3'
        with self.assertRaisesRegex(ValueError, 'identity mismatch'):
            provenance.validate_existing(release, self.case, tampered)


if __name__ == '__main__':
    unittest.main()
