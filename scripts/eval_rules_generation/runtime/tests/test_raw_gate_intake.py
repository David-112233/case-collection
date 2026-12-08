"""Original API text enters quality gates without rewriting frozen artifacts."""
import copy
import json
import unittest
from unittest.mock import patch

from scripts.model_output_generation import semantic_generation as sg
from scripts.model_output_generation import test_semantic_generation as fixtures
from scripts.eval_rules_generation.runtime import provenance, quality_gates


class RawGateIntakeTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.SemanticGenerationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def produce(self, content):
        f = self.fixture
        frozen = f.freeze()
        client = f.client()
        response = client.complete_with_usage()
        response.content = content
        response.raw_response = json.dumps({'id': response.response_id, 'model': response.model,
            'created': response.created, 'usage': response.usage,
            'choices': [{'finish_reason': 'stop', 'message': {'content': content}}]})
        result = sg.generate(f.freeze_path, 'kimi-k3', client=client, execute=True)
        receipt = sg.read(result['receipt_path'])
        self.assertEqual(receipt['status'], 'INCOMPLETE_OUTPUT')
        return frozen, result, receipt, sg.read(sg.checked(receipt['sources']['response']))

    def bind(self, frozen, result):
        f = self.fixture
        prep = f.case / 'evaluation_preparation/v3'
        sg.write(prep / 'evidence_spec.json', {'manual_path': 'rules_drafts/manual_v3/eval_rules.json'})
        release = {'case_id': 'case-213', 'bundle_id': 'new-executor', 'frozen_at': sg.now(),
                   'paths': {'case': f.case.relative_to(sg.ROOT).as_posix(),
                             'preparation': prep.relative_to(sg.ROOT).as_posix()},
                   'files': {v['path']: v['sha256'] for v in frozen['sources'].values()}}
        fixtures.bind_test_policy(release, prep, f.policy)
        with patch('scripts.eval_rules_generation.runtime.release.validate', return_value=release):
            manifest = provenance.bind_semantic(f.root / 'release.json', result['receipt_path'], f.root / 'subject.json')
        return release, manifest

    def test_fenced_html_enters_g4_with_every_original_byte_preserved(self):
        content = '```html\r\n<!doctype html><html><head></head><body>Page</body></html>\r\n```'
        frozen, result, receipt, raw = self.produce(content)
        original_receipt = sg.ref(result['receipt_path'])
        original_output = receipt['sources']['output']
        release, manifest = self.bind(frozen, result)
        self.assertEqual(sg.ref(result['receipt_path']), original_receipt)
        self.assertEqual(sg.ref(manifest['output_path']), original_output)
        self.assertEqual(sg.checked(original_output).read_bytes(), content.encode('utf-8'))
        declaration = manifest['generation_provenance']['raw_gate_intake']
        self.assertEqual(declaration['original_receipt_status'], 'INCOMPLETE_OUTPUT')
        self.assertEqual(declaration['policy'], 'raw-response-gate-intake/1.0')
        provenance.validate_semantic(release, self.fixture.case, manifest)
        gates = {g['gate_id']: g for g in quality_gates.evaluate(content, {}, {},
            {'navigation_ok': True, 'dom_complete': True, 'evaluable_content': True})}
        self.assertEqual(gates['G4']['verdict'], 'FAIL')
        self.assertEqual(gates['G1']['verdict'], 'PASS')

    def test_non_html_normal_response_is_admitted_for_browser_g1_decision(self):
        frozen, result, receipt, raw = self.produce('I cannot produce this page.')
        _, manifest = self.bind(frozen, result)
        self.assertEqual(sg.checked(receipt['sources']['output']).read_text(), raw['content'])
        gates = {g['gate_id']: g for g in quality_gates.evaluate(raw['content'], {}, {},
            {'navigation_ok': True, 'dom_complete': True, 'evaluable_content': False, 'failure_origin': 'model'})}
        self.assertEqual(gates['G1']['verdict'], 'FAIL')

    def test_length_missing_wire_usage_unknown_cost_and_drift_are_not_admitted(self):
        frozen, _, receipt, raw = self.produce('```html\n<html><body>Page</body></html>\n```')
        variants = []
        changed = copy.deepcopy(raw); changed['finish_reason'] = 'length'; variants.append((receipt, changed))
        changed = copy.deepcopy(raw); changed['raw_response'] = None; variants.append((receipt, changed))
        changed = copy.deepcopy(raw); changed['usage'] = {}; variants.append((receipt, changed))
        changed_receipt = {**receipt, 'cost_cny': None}; variants.append((changed_receipt, raw))
        changed_receipt = {**receipt, 'cost_cny': '99'}; variants.append((changed_receipt, raw))
        changed_receipt = {**receipt, 'status': 'SOURCE_DRIFT'}; variants.append((changed_receipt, raw))
        changed = copy.deepcopy(raw); wire = json.loads(changed['raw_response'])
        wire['choices'][0]['finish_reason'] = 'length'; changed['raw_response'] = json.dumps(wire)
        variants.append((receipt, changed))
        for changed_receipt, changed in variants:
            with self.subTest(receipt=changed_receipt['status'], finish=changed['finish_reason']):
                with self.assertRaises(ValueError):
                    provenance.raw_gate_intake(frozen, changed_receipt, changed)

    def test_new_manifest_must_explain_intake_and_tampering_still_rejected(self):
        frozen, result, receipt, raw = self.produce('```html\n<html><body>Page</body></html>\n```')
        release, manifest = self.bind(frozen, result)
        altered = copy.deepcopy(manifest)
        del altered['generation_provenance']['raw_gate_intake']
        with self.assertRaisesRegex(ValueError, 'intake declaration'):
            provenance.validate_semantic(release, self.fixture.case, altered)
        altered = copy.deepcopy(manifest); altered['output_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'output mismatch'):
            provenance.validate_semantic(release, self.fixture.case, altered)


if __name__ == '__main__':
    unittest.main()
