"""Root-cause and bounded transport regressions for 1.2; no API calls."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from scripts.eval_rules_generation.runtime import light_judge_v1_2 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, read, sha
from scripts.eval_rules_generation.runtime.light_batching import PLAN_VERSIONS, fits
from scripts.eval_rules_generation.runtime.tests.test_light_judge import (
    config as previous_config, task as previous_task, answer, reply,
)


def acquisition(ids, text='红色文字。'):
    return {'conditions': [{'evidence_id': eid, 'source_check': text, 'required_states': ['static']}
                           for eid in ids]}


def config(ids, **extra):
    cfg = previous_config(ids, **extra)
    plan = cfg['light_batch_plan']
    plan.update(version=PLAN_VERSIONS[light.PROTOCOL], protocol=light.PROTOCOL)
    plan['plan_sha256'] = fingerprint({k: v for k, v in plan.items() if k != 'plan_sha256'})
    cfg.update(judge_protocol=light.PROTOCOL,
               light_measurement_plan=light.build_measurement_plan(acquisition(ids)))
    cfg.update(extra)
    return cfg


def task(root, eid='R.C1', cid='n1'):
    t = previous_task(root, eid)
    q = t['request']; q['judge_protocol'] = light.PROTOCOL
    q['members'][0].update(member_id=cid, candidate_id=cid)
    q['resolution']['target']['members'][0]['candidate_id'] = cid
    q['samples'][0]['snapshot']['targets']['target'][0]['candidate_id'] = cid
    return t


def data_from_prompt(prompt):
    return json.loads(prompt.split('\nEVIDENCE_DATA\n', 1)[1].split('\nANSWER_FORMAT\n', 1)[0])


class MeasurementPreparationTests(unittest.TestCase):
    def test_numeric_gap_requires_explicit_field_or_reason_before_prepare(self):
        source = acquisition(['R.C1'], '值应为 12px。')
        draft = light.build_measurement_plan(source)
        self.assertEqual(draft['conditions'][0]['status'], 'REVIEW_REQUIRED')
        with self.assertRaisesRegex(ValueError, 'Unreviewed numeric'):
            light.load_measurement_plan({'light_measurement_plan': draft}, source)
        selected = light.build_measurement_plan(source, {'R.C1': {'style': ['paddingTop'], 'geometry': False}})
        self.assertEqual(light.load_measurement_plan({'light_measurement_plan': selected}, source), selected)

    def test_nonstyle_count_can_be_exempted_without_adding_geometry(self):
        source = acquisition(['R.C1'], '恰好有8个分类选项。')
        plan = light.build_measurement_plan(source, exceptions={'R.C1': '8为选项数量，由文案/可见选项判定，不是CSS测量。'})
        entry = plan['conditions'][0]
        self.assertEqual(entry['status'], 'EXEMPT')
        self.assertEqual(entry['fields'], {'style': [], 'geometry': False})
        light.load_measurement_plan({'light_measurement_plan': plan}, source)
        with self.assertRaises(ValueError):
            light.build_measurement_plan(source, exceptions={'R.C1': ''})

    def test_frozen_source_fields_and_plan_digest_cannot_drift(self):
        source = acquisition(['R.C1'])
        plan = light.build_measurement_plan(source)
        changed = copy.deepcopy(plan); changed['conditions'][0]['fields']['geometry'] = True
        with self.assertRaisesRegex(ValueError, 'changed after freezing'):
            light.load_measurement_plan({'light_measurement_plan': changed}, source)
        with self.assertRaisesRegex(ValueError, 'source condition changed'):
            light.load_measurement_plan({'light_measurement_plan': plan}, acquisition(['R.C1'], '白色文字。'))
        with self.assertRaisesRegex(ValueError, 'Runtime fields differ'):
            light.load_measurement_plan({'light_measurement_plan': plan,
                'light_measurement_fields_by_evidence': {'R.C1': {'style': ['fontSize']}}}, source)

    def test_numeric_gap_cannot_be_relabelled_visual_only(self):
        source = acquisition(['R.C1'], '值为12px。')
        plan = light.build_measurement_plan(source)
        plan['conditions'][0]['status'] = 'VISUAL_ONLY'
        plan['plan_sha256'] = fingerprint({k: v for k, v in plan.items() if k != 'plan_sha256'})
        with self.assertRaisesRegex(ValueError, 'preparation status'):
            light.load_measurement_plan({'light_measurement_plan': plan}, source)

    def test_prepare_requires_plan_and_keeps_local_gate_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['invoke_status'] = 'BLOCKED_INCOMPLETE_EVIDENCE'
            cfg = config(['R.C1']); cfg.pop('light_measurement_plan')
            with self.assertRaisesRegex(ValueError, 'frozen light_measurement_plan'):
                light.prepare(acquisition(['R.C1']), {}, [], root, cfg)
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch.object(light, '_image_sources', side_effect=AssertionError('No crop for missing evidence')):
                tasks, _ = light.prepare(acquisition(['R.C1']), {}, [{'evidence_id': 'R.C1', 'judge_required': True}],
                                         root, config(['R.C1']))
            self.assertEqual(tasks[0]['request']['invoke_status'], 'BLOCKED_INCOMPLETE_EVIDENCE')
            self.assertEqual(tasks[0]['request']['members'][0]['member_id'], 'n1')
            self.assertEqual(tasks[0]['request']['light_measurement_fields']['style'], ['backgroundColor', 'color'])


class ProjectionTests(unittest.TestCase):
    def test_bottom_color_and_literals_select_background_without_core_dump(self):
        for text in ('底色为灰色。', '底色为 #cccccc。', '#ccc。', 'rgb(204, 204, 204)。', 'rgba(1,2,3,0.5)。',
                     '值为rgb(204,204,204)。', '采用#cccccc且无装饰。'):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as folder:
                q = task(Path(folder))['request']; q['criterion']['source_condition'] = text
                node = q['samples'][0]['snapshot']['targets']['target'][0]
                node['computed_style'] = {'color': 'black', 'backgroundColor': 'rgb(204, 204, 204)',
                                          'fontFamily': 'Arial', 'borderTopWidth': '0px'}
                wire = light.project_request(q)
                styles = wire['states'][0]['measurements'][0]['style']
                self.assertEqual(styles['backgroundColor'], 'rgb(204, 204, 204)')
                self.assertNotIn('fontFamily', styles)
                self.assertNotIn('borderTopWidth', styles)

    def test_noncolor_hex_lengths_do_not_select_extra_properties(self):
        for text in ('编号#12345。', '编号#1234567。', '编号#1234g。'):
            fields = light._measurement_fields({'criterion': {'source_condition': text}})
            self.assertEqual(fields['style'], [])

    def test_visual_task_does_not_gain_styles_or_geometry(self):
        with tempfile.TemporaryDirectory() as folder:
            q = task(Path(folder))['request']; q['criterion']['source_condition'] = '图标可识别。'
            node = q['samples'][0]['snapshot']['targets']['target'][0]
            node['computed_style'] = {key: 'unused' for key in light.CORE_STYLE_FIELDS}
            node.pop('control', None)
            projected = light.project_request(q)
            self.assertNotIn('measurements', projected['states'][0])
            self.assertEqual(projected['states'][0]['sample_id'], q['samples'][0]['sample_id'])

    def test_context_has_condition_subset_and_page_ids_preserve_text_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            q = task(Path(folder), cid='m00005:text:0')['request']
            node = copy.deepcopy(q['samples'][0]['snapshot']['targets']['target'][0])
            node.update(candidate_id='m00005', computed_style={'color': 'red', 'fontSize': '18px', 'borderTopWidth': '0px'})
            q['samples'][0]['snapshot']['targets']['context'] = [node]
            q['context_members'] = [{'member_id': 'm00005', 'candidate_id': 'm00005', 'target': 'context', 'label': 'context'}]
            result = light.project_request(q)
            self.assertEqual(result['members'][0]['member_id'], 'm00005:text:0')
            self.assertEqual(result['context'][0]['member_id'], 'm00005')
            observed = next(m for m in result['states'][0]['measurements'] if m['member'] == 'm00005')
            self.assertEqual(observed['style'], {'color': 'red'})

    def test_label_shortening_does_not_touch_condition_or_input(self):
        with tempfile.TemporaryDirectory() as folder:
            q = task(Path(folder))['request']; q['members'][0]['label'] = '长' * 80
            result = light.project_request(q)
            self.assertEqual(len(result['members'][0]['label']), 40)
            self.assertEqual(result['condition'], q['criterion']['source_condition'])
            self.assertEqual(result['input'], q['source_fields'])
            self.assertEqual(len(q['members'][0]['label']), 80)

    def test_batch_shares_identity_without_accepting_member_aliases(self):
        from scripts.eval_rules_generation.runtime.light_judge_codec import decode_tasks
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a, b = task(root), task(root, 'R.C2')
            for t in (a, b):
                t['request']['samples'][0]['snapshot']['targets']['target'][0]['computed_style'] = {'color': 'red'}
            data, images = light.bundle([a, b])
            plain = decode_tasks(data)
            self.assertEqual(len(images), 1)
            self.assertEqual(plain['R.C1']['members'][0]['member_id'], 'n1')
            self.assertEqual(plain['R.C2']['members'][0]['member_id'], 'n1')
            b['request']['members'][0]['member_id'] = 'local-m1'
            with self.assertRaisesRegex(ValueError, 'page-global'):
                light.bundle([a, b])

    def test_same_element_in_distinct_capture_keeps_distinct_values(self):
        from scripts.eval_rules_generation.runtime.light_judge_codec import decode_tasks
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a, b = task(root), task(root, 'R.C2')
            a['request']['samples'][0]['snapshot']['targets']['target'][0]['computed_style'] = {'color': 'red'}
            b['request']['samples'][0]['sample_id'] = 'other-capture'
            b['request']['samples'][0]['snapshot']['targets']['target'][0]['computed_style'] = {'color': 'blue'}
            decoded = decode_tasks(light.bundle([a, b])[0])
            self.assertEqual(decoded['R.C1']['states'][0]['measurements'][0]['style']['color'], 'red')
            self.assertEqual(decoded['R.C2']['states'][0]['measurements'][0]['style']['color'], 'blue')

    def test_complete_prefix_tail_and_retry_reserve_match_transport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = task(root); cfg = config(['R.C1'], light_shared_images=a['sources'],
                light_input_fields={'layout': 'original input'}, source_code='original source',
                structured_output='json_schema', supports_json_schema=True)
            content, _, _, prompt, _ = light.build_content([a], root, cfg, format_retry=True)
            self.assertEqual(content[1]['type'], 'image_url')
            self.assertIn('INPUT_DATA', content[0]['text'])
            self.assertIn('PAGE_SOURCE_DATA', content[0]['text'])
            self.assertEqual(content[-1]['text'], light.answer_tail(True))
            self.assertEqual(prompt, '\n'.join(x['text'] for x in content if x['type'] == 'text'))
            schema_text = '\nRESPONSE_FORMAT\n' + light.dumps(light.response_format_for([a], cfg))
            self.assertEqual(light.estimate_batch([a], cfg)['characters'], len(prompt + schema_text))

    def test_oversized_evidence_keeps_member_cycles_and_global_context(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); q = t['request']
            q['criterion']['relationship'] = {'evaluation_unit': 'per_subject'}
            q['resolution']['target']['members'].append({'candidate_id': 'n2'})
            q['members'].append({'member_id': 'n2', 'candidate_id': 'n2', 'target': 'target', 'label': 'Two'})
            q['context_members'] = [{'member_id': 'ctx', 'candidate_id': 'ctx', 'target': 'context', 'label': 'Context'}]
            q['samples'][0]['iteration'] = {'member_id': 'n1'}
            second = copy.deepcopy(q['samples'][0]); second['sample_id'] = 's2'
            second['iteration'] = {'member_id': 'n2'}
            second['snapshot']['targets']['target'][0]['candidate_id'] = 'n2'
            second['asset_ids'] = ['a2']; q['samples'].append(second)
            Image.new('RGB', (100, 80), 'blue').save(root / 'second.png')
            t['sources'].append({**t['sources'][0], 'asset_id': 'a2', 'sample_id': 's2',
                                'path': 'second.png', 'sha256': sha(root / 'second.png')})
            cfg = config(['R.C1'], batch_max_images=1)
            parts = light._split_task(t, cfg)
            self.assertEqual([p['request']['samples'][0]['sample_id'] for p in parts], ['s1', 's2'])
            self.assertTrue(all(p['request']['context_members'][0]['member_id'] == 'ctx' for p in parts))
            self.assertTrue(all(fits([p], cfg) for p in parts))
            light.bundle(parts)


class TransportRegressionTests(unittest.TestCase):
    def test_bare_string_only_retries_bad_task_with_fixed_format_hint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); tasks = [task(root), task(root, 'R.C2')]; calls = []
            def send(prompt, urls):
                calls.append((list(data_from_prompt(prompt)['tasks']), prompt))
                return reply({'R.C1': answer(), 'R.C2': 'PASS'}) if len(calls) == 1 else reply({'R.C2': answer()})
            results = light.run_batches(tasks, root, root / 'out', config(['R.C1', 'R.C2']), send)
            self.assertEqual([c[0] for c in calls], [['R.C1', 'R.C2'], ['R.C2']])
            self.assertNotIn(light.FORMAT_RETRY, calls[0][1])
            self.assertEqual(calls[1][1].count(light.FORMAT_RETRY), 1)
            self.assertNotIn('validation_feedback', calls[1][1])
            self.assertTrue(all(r['verdict'] == 'PASS' and r['judge_protocol'] == light.PROTOCOL for r in results.values()))

    def test_valid_uncertainty_is_not_rejudged(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            def send(*args):
                calls.append(1); return reply({'R.C1': answer('UNRESOLVED', unresolved_members=['n1'])})
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), send)
            self.assertEqual(calls, [1])
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_json_schema_transport_is_explicit_and_bound_to_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            cfg = config(['R.C1'], structured_output='json_schema', supports_json_schema=True)
            class Client:
                halted = False
                def request_content(inner, content, limit, *, response_format):
                    calls.append(response_format); return reply({'R.C1': answer()})
            light.run_batches([t], root, root / 'out', cfg, Client())
            props = calls[0]['json_schema']['schema']['properties']['answers']['properties']['R.C1']['properties']
            self.assertEqual(props['failed_members']['items']['enum'], ['n1'])
            self.assertEqual(read(root / 'out/batches/001/attempt-01.json')['prompt_sha256'], light.PROMPT_SHA256)
            with self.assertRaisesRegex(ValueError, 'explicit'):
                light.run_batches([t], root, root / 'invalid', config(['R.C1'], structured_output='json_schema'),
                                  lambda *_: self.fail('No probe'))

    def test_local_block_and_disabled_execution_make_no_client(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); t['request']['invoke_status'] = 'BLOCKED_MISSING_STATE'
            result = light.run_batches([t], root, root / 'blocked', config(['R.C1']), lambda *_: self.fail('No API'))
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')
            rows = [{'evidence_id': 'R.C1', 'judge_required': True, 'judge_mode': 'mandatory', 'atoms': []}]
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch('scripts.eval_rules_generation.runtime.cost_control.CostClient', side_effect=AssertionError('No credentials')):
                result, record = light.execute(acquisition(['R.C1']), {}, rows, root, root / 'disabled',
                                               config(['R.C1'], enabled=False))
            self.assertEqual(record['api_calls'], 0)
            self.assertEqual(result[0]['verdict'], 'UNRESOLVED')


if __name__ == '__main__':
    unittest.main()
