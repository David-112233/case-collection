"""Opt-in Judge request de-duplication (case-221, 2026-11-24): defaults unchanged."""
import copy
import unittest

from scripts.eval_rules_generation.runtime import light_judge
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity


def _request():
    assets, samples = [], []
    for sid, state in (('s0000', 'wide'), ('s0001', 'narrow')):
        ids = []
        for kind in ('viewport', 'document_context'):
            aid = sid + '-' + kind
            assets.append({'asset_id': aid, 'kind': kind, 'sample_id': sid, 'width': 10, 'height': 10,
                           'sha256': aid, 'path': aid + '.png'})
            ids.append(aid)
        samples.append({'sample_id': sid, 'state_templates': [state], 'asset_ids': ids,
                        'snapshot': {'targets': {}}})
    return {'samples': samples, 'assets': assets}


class DocumentContextOnly(unittest.TestCase):
    def test_default_multistate_sends_viewports_and_drops_documents(self):
        chosen = light_judge._image_sources(_request(), '.', {})
        self.assertEqual([a['asset_id'] for a in chosen], ['s0000-viewport', 's0001-viewport'])

    def test_opt_in_sends_exactly_one_document_image_per_state(self):
        request = _request()
        chosen = light_judge._image_sources(request, '.', {'light_document_context_only': True})
        self.assertEqual([a['asset_id'] for a in chosen], ['s0000-document_context', 's0001-document_context'])
        self.assertEqual([s['asset_ids'] for s in request['samples']],
                         [['s0000-document_context'], ['s0001-document_context']])

    def test_opt_in_falls_back_when_no_document_image(self):
        request = _request()
        for sample in request['samples']:
            sample['asset_ids'] = [a for a in sample['asset_ids'] if a.endswith('viewport')]
        request['assets'] = [a for a in request['assets'] if a['kind'] == 'viewport']
        chosen = light_judge._image_sources(copy.deepcopy(request), '.', {'light_document_context_only': True})
        self.assertEqual(chosen, light_judge._image_sources(request, '.', {}))


class SingleReason(unittest.TestCase):
    def _req(self, reasons, judge):
        return {'failure_facts': [{'reason': r, 'member_id': 'm%d' % i} for i, r in enumerate(reasons)],
                'judge_reason': judge, 'allowed_evidence_refs': ['SR-01.C1', 'judge_reason']}

    def test_identical_reason_sent_once(self):
        out = severity.single_reason(self._req(['墙角线水平'], '墙角线水平'))
        self.assertEqual(out['judge_reason'], severity.SAME_REASON)
        self.assertEqual(out['failure_facts'][0]['reason'], '墙角线水平')
        self.assertIn('judge_reason', out['allowed_evidence_refs'])

    def test_different_reasons_kept(self):
        req = self._req(['a', 'b'], 'a / b')
        self.assertEqual(severity.single_reason(req), req)

    def test_prompt_template_unchanged(self):
        self.assertEqual(severity.PROMPT_SHA256, severity.protocol_prompt(severity.PROTOCOL)[1])


class TargetLabels(unittest.TestCase):
    """case-222 opt-in: a page target's text-derived label is replaced only when configured."""
    def _req(self):
        return {'members': [{'member_id': 'e1', 'target': 'page', 'label': 'Sign up first screen'}],
                'context_members': [{'member_id': 'c1', 'target': 'other', 'label': 'x'}]}

    def test_default_unchanged(self):
        from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as v
        req = self._req()
        v._apply_target_labels(req, {})
        self.assertEqual(req, self._req())

    def test_opt_in_replaces_named_target_only(self):
        from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as v
        req = self._req()
        v._apply_target_labels(req, {'light_target_labels': {'page': 'whole page'}})
        self.assertEqual(req['members'][0]['label'], 'whole page')
        self.assertEqual(req['context_members'][0]['label'], 'x')


if __name__ == '__main__':
    unittest.main()


class MultistateCropOnly(unittest.TestCase):
    """case-232: hover samples have only a viewport image; the crop is cut from it."""
    def _req(self, tmp):
        from PIL import Image
        import hashlib, os
        assets, samples = [], []
        for sid in ('s0000', 's0001'):
            path = os.path.join(tmp, sid + '-viewport.png')
            Image.new('RGB', (40, 30), 'white' if sid == 's0000' else 'gray').save(path)
            digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
            assets.append({'asset_id': sid + '-viewport', 'kind': 'viewport', 'sample_id': sid, 'width': 40, 'height': 30,
                           'sha256': digest, 'path': sid + '-viewport.png'})
            samples.append({'sample_id': sid, 'state_templates': ['hover'], 'asset_ids': [sid + '-viewport'],
                            'snapshot': {'targets': {'page': [{'box_viewport': {'x': 2, 'y': 2, 'width': 20, 'height': 10}}]}}})
        return {'samples': samples, 'assets': assets}

    def _kinds(self, config):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            chosen = light_judge._image_sources(self._req(tmp), tmp, {'light_asset_directory': tmp, **config})
            return [a['kind'] for a in chosen]

    def test_default_keeps_viewport_plus_crops(self):
        self.assertEqual(self._kinds({}), ['viewport', 'target_region', 'target_region'])

    def test_opt_in_sends_crops_only(self):
        self.assertEqual(self._kinds({'light_multistate_crop_only': True}), ['target_region', 'target_region'])
