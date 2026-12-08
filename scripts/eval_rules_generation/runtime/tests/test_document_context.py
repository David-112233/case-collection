"""Synthetic Chromium checks for supplemental document context, never model scoring."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from playwright.sync_api import sync_playwright

from scripts.eval_rules_generation.preparation.acquisition_rehearsal import run_scenario
from scripts.eval_rules_generation.preparation.evidence_packet import judge_handoff
from scripts.eval_rules_generation.runtime.evidence_collector import RuntimeRecorder, collect


LIMITS = {
    'enabled': True, 'scenario': 'initial_static',
    'max_width_css_px': 4096, 'max_height_css_px': 16384,
    'max_pixels': 16777216, 'max_png_bytes': 33554432,
}


def synthetic_source(width=1280, height=2400):
    return f'''<!doctype html><html><head><style>
html,body {{ margin:0;padding:0; }}
#page {{ width:{width}px;height:{height}px;background:linear-gradient(#abcdef,#123456); }}
#viewport-unit {{ width:100vw;height:100vh;box-sizing:border-box;border:2px solid black; }}
#end {{ position:absolute;top:{height-80}px;left:{width-100}px;width:90px;height:60px;background:#fedcba; }}
</style></head><body><main id="page"><div id="viewport-unit">Synthetic viewport unit</div>
<div id="end">Synthetic end</div></main></body></html>'''


def plan_and_certificate():
    targets = {
        key: {'status': 'RESOLVED', 'scope_complete': True, 'members': [
            {'candidate_id': key, 'selector': selector, 'kind': 'element'}]}
        for key, selector in [('page', '#page'), ('viewport-unit', '#viewport-unit'), ('end', '#end')]
    }
    plan = {
        'sampling': {'context_margin_px': 16, 'layout_stability': {
            'timeout_ms': 2000, 'sample_spacing_ms': 10, 'consecutive_equal_samples': 2}},
        'state_templates': {'static_initial': {'scenario': 'initial_static', 'allow_supplemental_views': True}},
        'scenarios': {'initial_static': {'driver': 'capture_initial'}},
        'resolved_target_keys': list(targets),
    }
    return plan, {'targets': targets}


class DocumentContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.page = self.browser.new_page(viewport={'width': 1280, 'height': 900}, java_script_enabled=False)
        self.addCleanup(self.page.close)

    def recorder(self, width=1280, height=2400, config=None):
        self.page.set_content(synthetic_source(width, height))
        self.page.evaluate('async()=>{await document.fonts.ready;}')
        plan, certificate = plan_and_certificate()
        return RuntimeRecorder(self.page, plan, certificate, Path(self.temp.name),
                               document_context=copy.deepcopy(LIMITS if config is None else config))

    def initial(self, rec):
        return rec.record(['static_initial'], rec.plan['resolved_target_keys'])[0]

    def document_asset(self, rec):
        assets = [a for a in rec.assets if a['kind'] == 'document_context']
        self.assertEqual(len(assets), 1)
        return assets[0]

    def assert_base_evidence_retained(self, rec, sample):
        self.assertEqual(sample['capture_status'], 'CAPTURED')
        self.assertEqual(sample['stability']['status'], 'PASS')
        assets = [a for a in rec.assets if a['asset_id'] in sample['asset_ids']]
        self.assertTrue(any(a['kind'] == 'viewport' for a in assets))
        self.assertTrue(any(a['kind'] == 'target_context' for a in assets))
        for asset in assets:
            self.assertTrue((rec.out / asset['path']).is_file())
        self.assertNotIn('verdict', sample)

    def test_long_document_retains_fixed_viewport_and_supplemental_tiles(self):
        rec = self.recorder()
        outcome = run_scenario(rec, 'initial_static')
        asset = self.document_asset(rec)
        self.assertEqual(outcome['restore'], 'PASS')
        self.assertGreater(outcome['viewport_tiles'], 1)
        self.assertEqual(asset['capture_validity']['status'], 'PASS')
        self.assertEqual(asset['document_bounds'], {'x': 0, 'y': 0, 'width': 1280, 'height': 2400})
        self.assertEqual(asset['pixel_size'], {'width': 1280, 'height': 2400})
        self.assertEqual(asset['css_to_image_scale'], {'x': 1, 'y': 1})
        self.assertFalse(asset['capture_validity']['is_truncated'])
        self.assertEqual(asset['state_before']['viewport'], {'width': 1280, 'height': 900})
        self.assertEqual(asset['state_before']['viewport'], asset['state_after']['viewport'])
        self.assertEqual(asset['state_before']['scroll'], asset['state_after']['scroll'])
        self.assertEqual(asset['layout_snapshot_sha256_before'], asset['layout_snapshot_sha256_after'])
        self.assertEqual(asset['linked_sample_snapshot_sha256'], asset['layout_snapshot_sha256_before'])
        member = next(m for m in asset['members'] if m['target'] == 'viewport-unit')
        self.assertEqual(member['box_document']['height'], 900)
        end = next(m for m in asset['members'] if m['target'] == 'end')
        self.assertEqual(end['box_document']['y'], 2320)
        self.assertEqual(asset['coordinate_space'], 'document_css_pixels')
        with Image.open(rec.out / asset['path']) as image:
            self.assertEqual(image.size, (1280, 2400))
            self.assertEqual(image.convert('RGB').getpixel((1250, 2370)), (254, 220, 186))
        for sample in rec.samples:
            self.assert_base_evidence_retained(rec, sample)
        self.assertEqual(len([s for s in rec.samples if 'document_context_capture' in s]), 1)
        self.assertEqual(self.page.viewport_size, {'width': 1280, 'height': 900})

    def test_horizontal_overflow_does_not_reflow_viewport_units(self):
        rec = self.recorder(width=1800, height=1200)
        sample = self.initial(rec)
        asset = self.document_asset(rec)
        self.assertEqual(asset['capture_validity']['status'], 'PASS')
        self.assertEqual(asset['pixel_size'], {'width': 1800, 'height': 1200})
        member = next(m for m in asset['members'] if m['target'] == 'viewport-unit')
        self.assertEqual(member['box_document']['width'], 1280)
        self.assertEqual(self.page.evaluate('()=>innerWidth'), 1280)
        self.assert_base_evidence_retained(rec, sample)

    def test_capability_height_limit_preserves_original_evidence_without_failure(self):
        config = dict(LIMITS, max_height_css_px=1000)
        rec = self.recorder(config=config)
        sample = self.initial(rec)
        self.assertEqual(sample['document_context_capture']['status'], 'UNRESOLVED')
        self.assertEqual(sample['document_context_capture']['reason'], 'DOCUMENT_CONTEXT_CAPABILITY_LIMIT')
        self.assertFalse(any(a['kind'] == 'document_context' for a in rec.assets))
        self.assert_base_evidence_retained(rec, sample)

    def test_layout_mutation_during_capture_keeps_image_but_rejects_certification(self):
        rec = self.recorder()
        original = self.page.screenshot

        def capture_then_mutate(**kwargs):
            data = original(**kwargs)
            if kwargs.get('full_page'):
                self.page.evaluate("()=>{document.querySelector('#viewport-unit').style.height='800px';}")
            return data

        with patch.object(self.page, 'screenshot', side_effect=capture_then_mutate):
            sample = self.initial(rec)
        asset = self.document_asset(rec)
        self.assertEqual(asset['capture_validity']['status'], 'UNRESOLVED')
        self.assertFalse(asset['capture_validity']['target_snapshot_unchanged'])
        self.assertTrue(asset['capture_validity']['png_size_matches_bounds'])
        self.assertNotEqual(asset['layout_snapshot_sha256_before'], asset['layout_snapshot_sha256_after'])
        self.assert_base_evidence_retained(rec, sample)

    def test_png_size_cap_is_uncertainty_and_raw_image_remains(self):
        rec = self.recorder(config=dict(LIMITS, max_png_bytes=1))
        sample = self.initial(rec)
        asset = self.document_asset(rec)
        self.assertEqual(asset['capture_validity']['status'], 'UNRESOLVED')
        self.assertFalse(asset['capture_validity']['within_png_byte_limit'])
        self.assertTrue((rec.out / asset['path']).is_file())
        self.assert_base_evidence_retained(rec, sample)

    def test_disabled_feature_keeps_existing_recorder_contract(self):
        rec = self.recorder(config={'enabled': False})
        sample = self.initial(rec)
        self.assertNotIn('document_context_capture', sample)
        self.assertFalse(any(a['kind'] == 'document_context' for a in rec.assets))
        self.assert_base_evidence_retained(rec, sample)

    def test_collect_config_delivers_validated_new_asset_to_handoff(self):
        source = synthetic_source(height=1800)
        path = Path(self.temp.name) / 'synthetic-document.html'
        path.write_text(source, encoding='utf-8')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        plan, certificate = plan_and_certificate()
        plan.update(case_id='synthetic-document', sources={'input_sha256': 'synthetic-input'})
        plan['state_templates']['static_initial']['iterate'] = 'once'
        plan['conditions'] = [{'evidence_id': 'SYNTHETIC.C1', 'required_states': ['static_initial'],
            'targets': ['page'], 'context_targets': ['page'], 'source_fields': [],
            'applicability': None, 'judge_request_plan': {'boundary': 'Synthetic interface test only'}}]
        certificate.update(contract_version='resolved-probes/1.0', case_id='synthetic-document',
            subject_sha256=digest, method='SYNTHETIC_DECLARED_PROBES', actor='program',
            candidate_ids=list(certificate['targets']))
        subject = {'case_id': 'synthetic-document', 'subject_kind': 'gt_diagnostic',
            'output_sha256': digest, 'input_sha256': 'synthetic-input', 'synthetic_fixture': True}
        policy = {'environment': {'viewport': {'width': 1280, 'height': 900}, 'device_scale_factor': 1,
            'locale': 'en-US', 'timezone_id': 'UTC', 'reduced_motion': 'reduce'}}
        output = Path(self.temp.name) / 'collection'
        packet = collect(self.browser, path, subject, plan, certificate, policy, {'status': 'TEST'}, {},
                         output, 'synthetic-plan', collector_config={'document_context': LIMITS})
        self.assertEqual(packet['collector_status'], 'CAPTURE_COMPLETED')
        saved = json.loads((output / 'evidence_package.json').read_text(encoding='utf-8'))
        self.assertEqual(packet, saved)
        envelope = judge_handoff(plan, saved, 'SYNTHETIC.C1', output)
        self.assertEqual(envelope['invoke_status'], 'READY_FOR_SUFFICIENCY_VALIDATION')
        images = [a for a in envelope['assets'] if a['kind'] == 'document_context']
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0]['capture_validity']['status'], 'PASS')
        self.assertIsNone(saved['formal_final_score'])


if __name__ == '__main__':
    unittest.main()
