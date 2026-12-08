"""Real Chromium per-option popup continuation and Collector dispatch."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

from scripts.eval_rules_generation.runtime.native_actions import run_popup
from scripts.eval_rules_generation.runtime.evidence_collector import RuntimeRecorder, collect
from scripts.eval_rules_generation.runtime.tests.test_native_dependencies import (
    ROOT, CASE, PLAN, COMPILED, CHOICES, fixture, certificate)


def cert(source):
    result = certificate()
    result['targets']['controls.contrast_text'] = copy.deepcopy(result['targets']['search.category.options'])
    result.update(contract_version='resolved-probes/1.0', case_id='case-004',
                  subject_sha256=hashlib.sha256(source.encode()).hexdigest(), method='SYNTHETIC_DECLARED_PROBES', actor='program',
                  candidate_ids=list(dict.fromkeys(m['candidate_id'] for t in result['targets'].values() for m in t['members'])))
    return result


class NativePopupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)
        cls.runs = {}
        for disabled_control in (False, True):
            source = fixture(disabled_control)
            page = cls.browser.new_page(viewport={'width': 1280, 'height': 900}, java_script_enabled=False)
            page.set_content(source)
            rec = RuntimeRecorder(page, PLAN, cert(source), Path(cls.temp.name) / ('all-disabled' if disabled_control else 'some-disabled'))
            outcome = run_popup(rec, 'category_popup')
            cls.runs[disabled_control] = (outcome, rec.samples)
            page.close()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.temp.cleanup()

    def test_disabled_options_do_not_stop_later_popup_capture(self):
        outcome, samples = self.runs[False]
        self.assertEqual(outcome['actual_options'], 8)
        self.assertEqual(len(outcome['popup_branches']), 8)
        opened = [s for s in samples if 'category_options_expanded' in s['state_templates']]
        self.assertEqual([s['iteration']['actual_option_index'] for s in opened], list(range(8)))
        for sample in opened:
            index = sample['iteration']['actual_option_index']
            popup = sample['native_popup']
            self.assertTrue(popup['pixel_signal']['detected'])
            self.assertEqual(popup['coverage_status'], 'NOT_JUDGED')
            self.assertEqual(sample['capture_status'], 'CAPTURED')
            if index in (1, 2):
                self.assertTrue(popup['requested_option_disabled'])
                self.assertFalse(popup['selection_action_performed'])
                self.assertFalse(popup['selected_index_confirmed'])
                self.assertEqual(popup['observed_selected_index'], 0)
            else:
                self.assertTrue(popup['selected_index_confirmed'])
        self.assertEqual(outcome['restore'], 'PASS')
        self.assertEqual([g['actual_option_index'] for g in outcome['action_gaps']
                          if g['type'] == 'NATIVE_OPTION_EFFECTIVELY_DISABLED'], [1, 2])

    def test_disabled_control_is_observed_without_fake_opened_states(self):
        outcome, samples = self.runs[True]
        self.assertEqual(len(samples), 8)
        self.assertTrue(all(not s['state_templates'] for s in samples))
        self.assertTrue(all(s['native_action_observation']['effective_disabled'] for s in samples))
        self.assertTrue(all(b['status'] == 'MODEL_ACTION_BLOCKED' for b in outcome['popup_branches']))
        self.assertTrue(all(g['type'] == 'NATIVE_CONTROL_EFFECTIVELY_DISABLED' for g in outcome['action_gaps']))
        self.assertEqual(outcome['restore'], 'PASS')

    def test_collector_dispatches_both_new_drivers_and_preserves_missing_choices(self):
        source = fixture(False)
        directory = Path(self.temp.name) / 'collector'
        directory.mkdir()
        subject_path = directory / 'synthetic.html'
        subject_path.write_text(source, encoding='utf-8')
        plan = copy.deepcopy(PLAN)
        plan['scenarios'] = {k: v for k, v in plan['scenarios'].items() if k in {'category_popup', 'category_selection'}}
        plan['state_templates'] = {k: v for k, v in plan['state_templates'].items() if v['scenario'] in plan['scenarios']}
        plan['conditions'] = [c for c in plan['conditions'] if c['evidence_id'] in {'SR-07.C2', 'SR-07.C8'}]
        resolution = cert(source)
        plan['resolved_target_keys'] = list(resolution['targets'])
        policy = json.loads((ROOT / 'scripts/eval_rules_generation/preparation/evaluation_policy.json').read_text(encoding='utf-8'))
        input_data = json.loads((CASE / 'input.json').read_text(encoding='utf-8'))
        subject = {'case_id': 'case-004', 'subject_kind': 'gt_diagnostic', 'synthetic_fixture': True,
                   'output_sha256': resolution['subject_sha256'], 'input_sha256': COMPILED['sources']['input_sha256']}
        packet = collect(self.browser, subject_path, subject, plan, resolution, policy, {'status': 'TEST'},
                         input_data, directory / 'evidence', 'synthetic-plan-sha')
        self.assertEqual([o['driver_contract'] for o in packet['scenario_outcomes']],
                         ['native-actual-option-popup/1.0', 'native-source-choice-actions/1.0'])
        checks = {c['evidence_id']: c for c in packet['conditions']}
        self.assertEqual(checks['SR-07.C2']['capture_status'], 'CAPTURED')
        self.assertEqual(checks['SR-07.C8']['capture_status'], 'INCOMPLETE')
        self.assertEqual({g['source_choice'] for g in checks['SR-07.C8']['capture_gaps'] if g.get('source_choice')}, {'Books', 'Electronics'})
        self.assertIsNone(packet['formal_final_score'])


if __name__ == '__main__':
    unittest.main()
