"""Synthetic protocol fixtures, never model judgments or human gold."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from scripts.eval_rules_generation.runtime import compact_judge as compact
from scripts.eval_rules_generation.runtime import light_judge as light
from scripts.eval_rules_generation.runtime.common import fingerprint, read, sha
from scripts.eval_rules_generation.runtime.light_batching import DEFAULT_LIMITS, VERSION
from scripts.eval_rules_generation.runtime.tests.test_judge_release import request


def config(ids, **extra):
    limits = {**DEFAULT_LIMITS, **{k: v for k, v in extra.items() if k in DEFAULT_LIMITS}}
    plan = {'version': VERSION, 'protocol': light.PROTOCOL, 'limits': limits, 'evidence_ids': ids,
            'batches': [{'batch_id': 'B1', 'evidence_ids': ids}]}
    plan['plan_sha256'] = fingerprint(plan)
    return {'judge_protocol': light.PROTOCOL, 'model': 'TEST', 'max_attempts': 2,
            'light_batch_plan': plan, **limits, **extra}


def task(root, eid='R.C1'):
    image = root / 'image.png'
    if not image.exists():
        Image.new('RGB', (100, 80), 'red').save(image)
    q = request()
    q.update(evidence_id=eid, invoke_status=light.READY, source_fields={'layout': 'exact original input'},
             criterion={'source_condition': '红色文字。'}, judge_protocol=light.PROTOCOL)
    q['assets'][0].update(path=image.name, sha256=sha(image), width=100, height=80)
    q['members'] = [{'member_id': 'm1', 'candidate_id': 'n1', 'target': 'target', 'label': 'Example'}]
    q['context_members'] = []
    return {'task_id': eid, 'evidence_id': eid, 'request': q, 'sources': q['assets']}


def answer(verdict='PASS', **extra):
    return {'verdict': verdict, 'reason': 'Synthetic answer', 'failed_members': [], 'unresolved_members': [], **extra}


def reply(answers, **extra):
    return {'model': 'TEST', 'finish_reason': 'stop', 'content': json.dumps({'answers': answers}), **extra}


class LightProjectionTests(unittest.TestCase):
    def test_allowlist_omits_proof_noise_preserves_frozen_text(self):
        with tempfile.TemporaryDirectory() as folder:
            t = task(Path(folder)); q = t['request']
            q.update(answer_skeleton={'secret': 'template'}, citation_guide={'proof': 1},
                     capture_gaps=['local'], source_provenance={'model': 'biased'})
            node = q['samples'][0]['snapshot']['targets']['target'][0]
            node.update(computed_style={'color': 'red', 'fontFamily': 'Unneeded', 'transitionDelay': '0s'},
                        paint_validation={'proof': 1}, runtime_observation={'hit_test': [1]})
            projected = light.project_request(q)
            self.assertEqual(projected['condition'], q['criterion']['source_condition'])
            self.assertEqual(projected['input'], q['source_fields'])
            wire = json.dumps(projected)
            for banned in ('answer_skeleton', 'citation_guide', 'paint_validation', 'capture_gaps',
                           'hit_test', 'sample_reviews', 'source_provenance', 'fontFamily'):
                self.assertNotIn(banned, wire)
            self.assertEqual(projected['states'][0]['measurements'][0]['style'], {'color': 'red'})
            self.assertIn('answer_skeleton', q)

    def test_bundle_roundtrip_shared_images_and_compact_switch(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = task(root); b = task(root, 'R.C2')
            cfg = config(['R.C1', 'R.C2'], light_shared_images=a['sources'])
            data, assets = light.bundle([a, b], config=cfg)
            self.assertEqual(len(assets), 1)
            decoded = compact.expand(data['tasks'], data['facts'])
            self.assertEqual(decoded['R.C1']['states'][0]['images'], [1])
            self.assertEqual(compact.bundle([a, b], cfg), (data, assets))

    def test_common_sense_condition_still_receives_complete_original_input_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['source_fields'] = {'common_sense': 'derived usability explanation'}
            original = {'business_background': 'Original context 原文',
                        'functional_requirements': ['Original function A', 'Original function B'],
                        'layout_constraints': '原始布局完整保留', 'forbidden': ['JavaScript']}
            cfg = config(['R.C1'])
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            with patch.object(light, 'prepare_envelope', return_value=t['request']):
                tasks, _ = light.prepare(plan, {'input_fields': original},
                                        [{'evidence_id': 'R.C1', 'judge_required': True}], root, cfg)
            content, data, _, _, _ = light.build_content(tasks, root, cfg)
            supplied = json.loads(content[0]['text'].split('\nINPUT_DATA\n')[1])
            self.assertEqual(supplied, original)
            self.assertEqual(cfg['light_input_fields'], original)
            decoded = compact.expand(data['tasks'], data['facts'])
            self.assertNotIn('input', decoded['R.C1'])
            self.assertNotIn('common_sense', json.dumps(content, ensure_ascii=False))
            self.assertNotIn('derived usability explanation', json.dumps(content))

    def test_stale_shared_input_is_rejected_before_request_building(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(ValueError, 'Shared original input'):
                light.prepare({}, {'input_fields': {'functional_requirements': 'current'}}, [], root,
                              config([], light_input_fields={'functional_requirements': 'stale'}))

    def test_cache_prefix_keeps_instructions_source_and_common_image_before_tasks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = task(root); b = task(root, 'R.C2')
            cfg = config(['R.C1', 'R.C2'], source_code='<style>data</style>', light_shared_images=a['sources'])
            left = light.build_content([a], root, cfg)[0]
            right = light.build_content([b], root, cfg)[0]
            self.assertEqual(left[:2], right[:2])
            self.assertIn('PAGE_SOURCE_DATA', left[0]['text'])
            self.assertEqual(left[1]['type'], 'image_url')
            self.assertIn('EVIDENCE_DATA', left[2]['text'])
            self.assertNotEqual(left[2], right[2])

    def test_multistate_crop_keeps_states_and_only_one_global_viewport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); q = t['request']
            q['assets'][0]['kind'] = 'viewport'
            q['samples'][0]['snapshot']['targets']['target'][0].update(
                box_viewport={'x': 20, 'y': 20, 'width': 10, 'height': 10}, intersects_viewport=True)
            second = copy.deepcopy(q['samples'][0])
            # Same wildcard template, distinct selections: still multiple states.
            q['samples'][0]['state_templates'] = ['category_selected[*]']
            q['samples'][0]['iteration'] = {'choice_text': 'All'}
            second.update(sample_id='s2', state_templates=['category_selected[*]'],
                          iteration={'choice_text': 'Books'}, asset_ids=['a2'])
            q['samples'].append(second)
            q['assets'].append({**q['assets'][0], 'asset_id': 'a2', 'sample_id': 's2'})
            original = sha(root / 'image.png')
            light._image_sources(q, root, {'light_asset_directory': str(root / 'new_crops')})
            self.assertEqual(sum(a['kind'] == 'viewport' for a in q['assets']), 1)
            self.assertTrue(all(s['asset_ids'] for s in q['samples']))
            crops = [a for a in q['assets'] if a['kind'] == 'target_region']
            self.assertTrue(crops)
            self.assertEqual((crops[0]['width'], crops[0]['height']), (26, 26))
            self.assertEqual(sha(root / 'image.png'), original)

    def test_output_estimate_grows_by_evidence_and_ids_without_answer_skeleton(self):
        with tempfile.TemporaryDirectory() as folder:
            t = task(Path(folder)); cfg = config(['R.C1'])
            self.assertEqual(light.estimate_batch([t], cfg)['tasks'], 1)
            self.assertGreater(light.estimate_batch([t, t], cfg)['output_tokens'], light.estimate_batch([t], cfg)['output_tokens'])
            self.assertNotIn('answer_skeleton', t['request'])


class LightRunTests(unittest.TestCase):
    def test_only_missing_ids_retry_without_feedback_and_successes_retained(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); tasks = [task(root), task(root, 'R.C2')]; calls = []
            def call(prompt, urls):
                self.assertNotIn('validation_feedback', prompt)
                data = json.loads(prompt.split('\nEVIDENCE_DATA\n')[1])
                ids = list(data['tasks']); calls.append(ids)
                return reply({ids[0]: answer()})
            result = light.run_batches(tasks, root, root / 'out', config(['R.C1', 'R.C2']), call)
            self.assertEqual(calls, [['R.C1', 'R.C2'], ['R.C2']])
            self.assertTrue(all(r['verdict'] == 'PASS' for r in result.values()))

    def test_invalid_json_retries_batch_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            def call(*args):
                calls.append(1)
                return reply({'R.C1': answer()}) if len(calls) == 2 else reply({}, content='{')
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
            self.assertEqual(len(calls), 2)
            self.assertEqual(result['R.C1']['verdict'], 'PASS')

    def test_illegal_verdict_empty_reason_unknown_member_do_not_retry(self):
        for bad in (answer('MAYBE'), answer(reason=' '), answer(failed_members=['unknown'])):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); t = task(root); calls = []
                def call(*args):
                    calls.append(1); return reply({'R.C1': bad})
                result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
                self.assertEqual(len(calls), 1)
                self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_transport_and_model_errors_do_not_retry(self):
        for failure in ('network', 'model'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); t = task(root); calls = []
                def call(*args):
                    calls.append(1)
                    if failure == 'network': raise TimeoutError('synthetic')
                    return reply({'R.C1': answer()}, model='WRONG')
                result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
                self.assertEqual(len(calls), 1)
                self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_local_capture_failure_never_sent(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['invoke_status'] = 'BLOCKED_INCOMPLETE_EVIDENCE'
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), lambda *_: self.fail('No API'))
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_ordered_transport_and_hashes_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            class Client:
                halted = False
                def request_content(inner, content, limit):
                    self.assertEqual(content[0]['type'], 'text')
                    self.assertGreater(limit, 0)
                    return reply({'R.C1': answer()})
            light.run_batches([t], root, root / 'out', config(['R.C1']), Client())
            record = read(root / 'out/batches/001/attempt-01.json')
            self.assertEqual(record['judge_protocol'], light.PROTOCOL)
            self.assertEqual(record['prompt_sha256'], light.PROMPT_SHA256)
            self.assertEqual(record['judge_model'], 'TEST')
            self.assertTrue(record['request_sha256'])

    def test_prepare_one_task_per_evidence_no_legacy_skeleton(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch('scripts.eval_rules_generation.runtime.compact_judge.add_answer_skeleton', side_effect=AssertionError('legacy')):
                tasks, groups = light.prepare(plan, {}, [{'evidence_id': 'R.C1', 'judge_required': True}], root, config(['R.C1']))
            self.assertEqual([t['task_id'] for t in tasks], ['R.C1'])
            self.assertEqual(len(groups[0]['parts']), 1)

    def test_oversized_single_evidence_splits_only_in_source_order(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['criterion']['relationship'] = {'evaluation_unit': 'per_subject'}
            t['request']['resolution']['target']['members'].append({'candidate_id': 'n2'})
            t['request']['members'].append({'member_id': 'm2', 'candidate_id': 'n2', 'target': 'target', 'label': 'Two'})
            t['request']['samples'][0]['iteration'] = {'member_id': 'n1'}
            second = copy.deepcopy(t['request']['samples'][0]); second['sample_id'] = 's2'
            second['iteration'] = {'member_id': 'n2'}
            second['snapshot']['targets']['target'][0]['candidate_id'] = 'n2'
            second['asset_ids'] = ['a2']; t['request']['samples'].append(second)
            Image.new('RGB', (100, 80), 'blue').save(root / 'second.png')
            t['sources'].append({**t['sources'][0], 'asset_id': 'a2', 'sample_id': 's2',
                                  'path': 'second.png', 'sha256': sha(root / 'second.png')})
            parts = light._split_task(t, config(['R.C1'], batch_max_images=1))
            self.assertEqual([p['task_id'] for p in parts], ['R.C1/part-001', 'R.C1/part-002'])
            self.assertEqual([p['request']['samples'][0]['sample_id'] for p in parts], ['s1', 's2'])
            self.assertTrue(all(p['split_reason'] for p in parts))

    def test_oversized_relation_keeps_full_cycles_local_unresolved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['criterion']['relationship'] = {'evaluation_unit': 'whole_group'}
            second = copy.deepcopy(t['request']['samples'][0]); second['sample_id'] = 's2'
            t['request']['samples'].append(second)
            parts = light._split_task(t, config(['R.C1'], batch_max_characters=100))
            self.assertEqual(len(parts), 1)
            self.assertEqual(len(parts[0]['request']['samples']), 2)
            self.assertEqual(parts[0]['request']['invoke_status'], 'BLOCKED_LIGHT_INDIVISIBLE_UNIT_OVER_LIMIT')

    def test_prepare_inherits_limits_only_in_frozen_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            cfg = config(['R.C1'], batch_max_characters=100)
            cfg = {k: v for k, v in cfg.items() if k not in DEFAULT_LIMITS}
            with patch.object(light, 'prepare_envelope', return_value=t['request']):
                tasks, _ = light.prepare(plan, {}, [{'evidence_id': 'R.C1', 'judge_required': True}], root, cfg)
            self.assertEqual(cfg['batch_max_characters'], 100)
            self.assertEqual(tasks[0]['request']['invoke_status'], 'BLOCKED_LIGHT_INDIVISIBLE_UNIT_OVER_LIMIT')

    def test_disabled_execute_does_not_construct_client(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            rows = [{'evidence_id': 'R.C1', 'judge_required': True, 'judge_mode': 'mandatory', 'atoms': []}]
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch('scripts.eval_rules_generation.runtime.cost_control.CostClient', side_effect=AssertionError('No transport')):
                result, record = light.execute(plan, {}, rows, root, root / 'out', config(['R.C1'], enabled=False))
            self.assertEqual(result[0]['verdict'], 'UNRESOLVED')
            self.assertEqual(record['api_calls'], 0)

    def test_owned_client_receives_materialized_plan_limits_and_common_images(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            rows = [{'evidence_id': 'R.C1', 'judge_required': True, 'judge_mode': 'mandatory', 'atoms': []}]
            cfg = config(['R.C1'], enabled=True)
            cfg = {k: v for k, v in cfg.items() if k not in DEFAULT_LIMITS}
            class Client:
                halted = True
                calls = 0
                def __init__(inner, actual, ledger):
                    self.assertIn('light_shared_images', actual)
                    self.assertEqual(actual['max_output_tokens'], DEFAULT_LIMITS['max_output_tokens'])
                def close(inner): pass
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch('scripts.eval_rules_generation.runtime.cost_control.CostClient', Client):
                _, record = light.execute(plan, {}, rows, root, root / 'out', cfg)
            self.assertEqual(record['api_calls'], 0)


if __name__ == '__main__':
    unittest.main()
