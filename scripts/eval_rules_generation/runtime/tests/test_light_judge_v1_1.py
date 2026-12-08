"""Offline contract regressions for the reviewed protocol; no model calls."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from scripts.eval_rules_generation.runtime import compact_judge as compact
from scripts.eval_rules_generation.runtime import light_judge as previous
from scripts.eval_rules_generation.runtime import light_judge_v1_1 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, read, sha
from scripts.eval_rules_generation.runtime.light_batching import fits, PLAN_VERSIONS
from scripts.eval_rules_generation.runtime.tests.test_light_judge import (
    config as previous_config, task as previous_task, answer, reply,
)


def config(ids, **extra):
    cfg = previous_config(ids, **extra)
    plan = cfg['light_batch_plan']
    plan.update(version=PLAN_VERSIONS[light.PROTOCOL], protocol=light.PROTOCOL)
    plan['plan_sha256'] = fingerprint({k: v for k, v in plan.items() if k != 'plan_sha256'})
    cfg['judge_protocol'] = light.PROTOCOL
    return cfg


def task(root, eid='R.C1'):
    t = previous_task(root, eid)
    t['request']['judge_protocol'] = light.PROTOCOL
    t['request']['members'][0]['member_id'] = eid + '.m1'
    return t


def data_from_prompt(prompt):
    return json.loads(prompt.split('\nEVIDENCE_DATA\n', 1)[1].split('\nANSWER_FORMAT\n', 1)[0])


class LightProjectionV11Tests(unittest.TestCase):
    def test_visible_facts_instruction_and_old_prompt_preserved(self):
        self.assertIn('Clearly visible screenshot facts are sufficient', light.PROMPT)
        self.assertIn('Do not require source code or numeric proof', light.PROMPT)
        self.assertNotEqual(light.PROMPT_SHA256, previous.PROMPT_SHA256)
        self.assertEqual(previous.PROTOCOL, 'light-judge/1.0')
        self.assertNotIn('Clearly visible screenshot facts are sufficient', previous.PROMPT)

    def test_bottom_color_hex_literal_keeps_fixed_core_and_keyword_additions(self):
        with tempfile.TemporaryDirectory() as folder:
            q = task(Path(folder))['request']
            q['criterion']['source_condition'] = '底色为 #cccccc，圆角。'
            node = q['samples'][0]['snapshot']['targets']['target'][0]
            styles = {key: 'synthetic' for key in light.CORE_STYLE_FIELDS}
            styles.update(backgroundColor='rgb(204, 204, 204)', borderRadius='2px', opacity='0.8',
                          transitionDelay='0s')
            node.update(computed_style=styles, box_viewport={'x': 1, 'y': 2, 'width': 3, 'height': 4})
            q['light_measurement_fields'] = {'style': ['opacity'], 'geometry': False}
            result = light.project_request(q)['states'][0]['measurements'][0]
            self.assertTrue(light.CORE_STYLE_FIELDS <= result['style'].keys())
            self.assertEqual(result['style']['backgroundColor'], 'rgb(204, 204, 204)')
            self.assertIn('borderRadius', result['style'])
            self.assertIn('opacity', result['style'])
            self.assertNotIn('transitionDelay', result['style'])
            self.assertEqual(result['box'], node['box_viewport'])
            # The historical keyword-only projection is not changed in place.
            self.assertEqual(previous.project_request(q)['states'][0]['measurements'][0]['style'], {'opacity': '0.8'})

    def test_prepare_namespaces_subject_and_context_before_size_estimate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root, 'SR-30.C4'); q = t['request']
            node = copy.deepcopy(q['samples'][0]['snapshot']['targets']['target'][0])
            node['candidate_id'] = 'ctx'
            q['samples'][0]['snapshot']['targets']['context'] = [node]
            plan = {'conditions': [{'evidence_id': 'SR-30.C4', 'required_states': ['static']}]}
            seen = []
            def split(actual, cfg):
                seen.append(actual['request']['members'][0]['member_id'])
                return [actual]
            with patch.object(light, 'prepare_envelope', return_value=q), patch.object(light, '_split_task', split):
                tasks, _ = light.prepare(plan, {}, [{'evidence_id': 'SR-30.C4', 'judge_required': True}],
                                         root, config(['SR-30.C4']))
            self.assertEqual(seen, ['SR-30.C4.m1'])
            self.assertEqual(tasks[0]['request']['context_members'][0]['member_id'], 'SR-30.C4.c1')

    def test_facts_never_cross_task_scope_but_images_are_shared(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); tasks = [task(root, 'SR-30.C4'), task(root, 'SR-31.C3')]
            for t in tasks:
                q = t['request']
                q['samples'][0]['snapshot']['targets']['target'][0]['computed_style'] = {
                    'backgroundColor': 'rgb(204, 204, 204)', 'fontFamily': 'Arial, sans-serif', 'fontSize': '12px'}
                q['samples'].append(copy.deepcopy(q['samples'][0]))
            data, images = light.bundle(tasks, config=config([t['task_id'] for t in tasks]))
            self.assertEqual(len(images), 1)
            self.assertNotIn('facts', data)
            for t in tasks:
                own = data['tasks'][t['task_id']]
                self.assertTrue(own['facts'])
                decoded = compact.expand(own['data'], own['facts'])
                self.assertEqual(decoded['members'][0]['member_id'], t['task_id'] + '.m1')
                self.assertEqual(decoded['states'][0]['images'], [1])
                other = 'SR-31.C3.m1' if t['task_id'] == 'SR-30.C4' else 'SR-30.C4.m1'
                self.assertNotIn(other, json.dumps(own))
            tasks[1]['request']['members'][0]['member_id'] = tasks[0]['request']['members'][0]['member_id']
            with self.assertRaisesRegex(ValueError, 'unique across tasks'):
                light.bundle(tasks)

    def test_stable_complete_prefix_and_format_after_last_image(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = task(root); b = task(root, 'R.C2')
            cfg = config(['R.C1', 'R.C2'], light_input_fields={'layout': '完整input', 'function': ['original A', 'original B']},
                         source_code='<style>page data</style>', light_shared_images=a['sources'])
            left, data, _, prompt, _ = light.build_content([a], root, cfg)
            right = light.build_content([b], root, cfg)[0]
            self.assertEqual(left[:2], right[:2])
            self.assertEqual(left[1]['type'], 'image_url')
            self.assertIn('INPUT_DATA', left[0]['text'])
            self.assertIn('original B', left[0]['text'])
            self.assertIn('PAGE_SOURCE_DATA', left[0]['text'])
            self.assertEqual(left[-1], {'type': 'text', 'text': light.answer_tail()})
            self.assertEqual(prompt, '\n'.join(p['text'] for p in left if p['type'] == 'text'))
            self.assertEqual(prompt, light.request_text(data, cfg))
            decoded = compact.expand(data['tasks']['R.C1']['data'], data['tasks']['R.C1']['facts'])
            self.assertNotIn('input', decoded)
            no_common = light.build_content([a], root, config(['R.C1']))[0]
            self.assertEqual(no_common[-2]['type'], 'image_url')
            self.assertEqual(no_common[-1]['type'], 'text')

    def test_exact_text_schema_and_retry_reminder_are_reserved_in_limits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            cfg = config(['R.C1'], structured_output='json_schema', supports_json_schema=True)
            content, _, _, prompt, _ = light.build_content([t], root, cfg, format_retry=True)
            schema_text = '\nRESPONSE_FORMAT\n' + light.dumps(light.response_format_for([t], cfg))
            stats = light.estimate_batch([t], cfg)
            self.assertEqual(stats['characters'], len(prompt + schema_text))
            self.assertEqual(stats['schema_characters'], len(schema_text))
            self.assertEqual(stats['characters'] - stats['request_characters'], len('\n' + light.FORMAT_RETRY))
            self.assertGreater(stats['estimated_input_tokens'], light.estimate_batch([t], config(['R.C1']))['estimated_input_tokens'])

    def test_schema_requires_explicit_support_and_lists_per_task_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); tasks = [task(root), task(root, 'R.C2')]
            self.assertEqual(light.response_format_for(tasks, {}), {'type': 'json_object'})
            with self.assertRaisesRegex(ValueError, 'explicit'):
                light.response_format_for(tasks, {'structured_output': 'json_schema'})
            with self.assertRaisesRegex(ValueError, 'no fallback'):
                light.response_format_for(tasks, {'structured_output': 'auto', 'supports_json_schema': True})
            fmt = light.response_format_for(tasks, {'structured_output': 'json_schema', 'supports_json_schema': True})
            answers = fmt['json_schema']['schema']['properties']['answers']
            self.assertEqual(answers['required'], ['R.C1', 'R.C2'])
            per_task = answers['properties']['R.C1']
            self.assertEqual(set(per_task['required']), {'verdict', 'reason', 'failed_members', 'unresolved_members'})
            self.assertEqual(per_task['properties']['failed_members']['items']['enum'], ['R.C1.m1'])

    def test_output_reservation_accounts_for_both_long_member_lists(self):
        with tempfile.TemporaryDirectory() as folder:
            t = task(Path(folder)); members = t['request']['members']
            members[:] = [{'member_id': 'A-long-evidence-identifier.C1.m' + str(i)} for i in range(1, 101)]
            both_lists = light.dumps({'failed_members': [m['member_id'] for m in members],
                                     'unresolved_members': [m['member_id'] for m in members]})
            self.assertGreater(light._output_estimate([t]), len(both_lists) * 0.5)

    def test_oversized_shards_keep_cycles_and_unique_context_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); q = t['request']
            q['criterion']['relationship'] = {'evaluation_unit': 'per_subject'}
            q['resolution']['target']['members'].append({'candidate_id': 'n2'})
            q['members'].append({'member_id': 'R.C1.m2', 'candidate_id': 'n2', 'target': 'target', 'label': 'Two'})
            q['context_members'] = [{'member_id': 'R.C1.c1', 'candidate_id': 'ctx', 'target': 'context', 'label': 'Context'}]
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
            self.assertEqual([p['task_id'] for p in parts], ['R.C1/part-001', 'R.C1/part-002'])
            self.assertEqual([p['request']['samples'][0]['sample_id'] for p in parts], ['s1', 's2'])
            self.assertTrue(all(fits([p], cfg) for p in parts))
            light.bundle(parts)  # Rejects duplicated context IDs if the namespace is lost.
            relation = task(root); relation['request']['criterion']['relationship'] = {'evaluation_unit': 'whole_group'}
            result = light._split_task(relation, config(['R.C1'], batch_max_characters=100))
            self.assertEqual(result[0]['request']['invoke_status'], 'BLOCKED_LIGHT_INDIVISIBLE_UNIT_OVER_LIMIT')


class LightRunV11Tests(unittest.TestCase):
    def test_bare_string_only_retries_bad_task_with_one_fixed_reminder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); tasks = [task(root), task(root, 'R.C2')]; calls = []
            def call(prompt, urls):
                ids = list(data_from_prompt(prompt)['tasks']); calls.append((ids, prompt))
                self.assertNotIn('validation_feedback', prompt)
                return reply({'R.C1': answer(), 'R.C2': 'PASS'}) if len(calls) == 1 else reply({'R.C2': answer()})
            result = light.run_batches(tasks, root, root / 'out', config(['R.C1', 'R.C2']), call)
            self.assertEqual([c[0] for c in calls], [['R.C1', 'R.C2'], ['R.C2']])
            self.assertNotIn(light.FORMAT_RETRY, calls[0][1])
            self.assertEqual(calls[1][1].count(light.FORMAT_RETRY), 1)
            self.assertTrue(all(r['verdict'] == 'PASS' for r in result.values()))

    def test_top_level_string_map_is_repaired_by_fixed_format_reminder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            def call(prompt, urls):
                calls.append(prompt)
                return reply({}, content='{"R.C1":"PASS"}') if len(calls) == 1 else reply({'R.C1': answer()})
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
            self.assertEqual(len(calls), 2)
            self.assertIn(light.FORMAT_RETRY, calls[1])
            self.assertEqual(result['R.C1']['verdict'], 'PASS')

    def test_all_contract_fields_required_and_bad_answers_stop_at_limit(self):
        malformed = [answer('MAYBE'), answer(reason=' '), answer(failed_members=['foreign.m1']),
                     {k: v for k, v in answer().items() if k != 'unresolved_members'}, 'PASS']
        for bad in malformed:
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); t = task(root); calls = []
                def call(*args):
                    calls.append(1); return reply({'R.C1': bad})
                result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
                self.assertEqual(len(calls), 2)
                self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_valid_uncertainty_never_triggers_rejudgment(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            def call(*args):
                calls.append(1)
                return reply({'R.C1': answer('UNRESOLVED', unresolved_members=['R.C1.m1'])})
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
            self.assertEqual(len(calls), 1)
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_parse_failure_retries_and_keeps_parseable_truncated_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            def call(prompt, urls):
                calls.append(prompt)
                return reply({}, content='{') if len(calls) == 1 else reply({'R.C1': answer()}, finish_reason='length')
            result = light.run_batches([t], root, root / 'out', config(['R.C1']), call)
            self.assertEqual(len(calls), 2)
            self.assertIn(light.FORMAT_RETRY, calls[1])
            self.assertEqual(result['R.C1']['verdict'], 'PASS')

    def test_schema_transport_records_actual_contract_and_prompt_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            cfg = config(['R.C1'], structured_output='json_schema', supports_json_schema=True)
            class Client:
                halted = False
                def request_content(inner, content, limit, *, response_format):
                    calls.append(response_format)
                    self.assertEqual(content[-1]['text'], light.answer_tail())
                    return reply({'R.C1': answer()})
            light.run_batches([t], root, root / 'out', cfg, Client())
            record = read(root / 'out/batches/001/attempt-01.json')
            self.assertEqual(calls, [light.response_format_for([t], cfg)])
            self.assertEqual(record['response_format'], calls[0])
            self.assertEqual(record['judge_protocol'], light.PROTOCOL)
            self.assertEqual(record['prompt_sha256'], light.PROMPT_SHA256)
            self.assertTrue(record['request_sha256'])

    def test_schema_not_configured_is_rejected_without_probe(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            with self.assertRaisesRegex(ValueError, 'explicit'):
                light.run_batches([t], root, root / 'out', config(['R.C1'], structured_output='json_schema'),
                                  lambda *_: self.fail('No probe'))

    def test_schema_transport_failure_does_not_fallback_or_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root); calls = []
            class Client:
                halted = False
                def request_content(inner, content, limit, *, response_format):
                    calls.append(response_format); raise RuntimeError('Synthetic unsupported schema')
            result = light.run_batches([t], root, root / 'out',
                config(['R.C1'], structured_output='json_schema', supports_json_schema=True), Client())
            self.assertEqual(len(calls), 1)
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_local_capture_gate_and_disabled_execution_never_construct_transport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); t = task(root)
            t['request']['invoke_status'] = 'BLOCKED_INCOMPLETE_EVIDENCE'
            result = light.run_batches([t], root, root / 'local', config(['R.C1']), lambda *_: self.fail('No API'))
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')
            plan = {'conditions': [{'evidence_id': 'R.C1', 'required_states': ['static']}]}
            rows = [{'evidence_id': 'R.C1', 'judge_required': True, 'judge_mode': 'mandatory', 'atoms': []}]
            with patch.object(light, 'prepare_envelope', return_value=t['request']), \
                 patch('scripts.eval_rules_generation.runtime.cost_control.CostClient', side_effect=AssertionError('No credentials')):
                result, record = light.execute(plan, {}, rows, root, root / 'disabled', config(['R.C1'], enabled=False))
            self.assertEqual(record['api_calls'], 0)
            self.assertEqual(result[0]['verdict'], 'UNRESOLVED')


if __name__ == '__main__':
    unittest.main()
