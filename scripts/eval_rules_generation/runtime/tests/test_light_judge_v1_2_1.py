"""Offline exact-match and bounded recheck regressions; no API clients."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import light_judge_v1_2 as old
from scripts.eval_rules_generation.runtime import light_judge_v1_2_1 as light
from scripts.eval_rules_generation.runtime.common import fingerprint, read
from scripts.eval_rules_generation.runtime.tests.test_light_judge_v1_2 import task, config
from scripts.eval_rules_generation.runtime.tests.test_light_judge import answer, reply


def cfg(ids):
    value = config(ids)
    value['judge_protocol'] = light.PROTOCOL
    for key in ('light_batch_plan', 'light_measurement_plan'):
        plan = value[key]
        plan.update(protocol=light.PROTOCOL, version=plan['version'] + '.1')
        plan['plan_sha256'] = fingerprint({k: v for k, v in plan.items() if k != 'plan_sha256'})
    return value


def fixture(root):
    value = task(root)
    q = value['request']
    q['judge_protocol'] = light.PROTOCOL
    q['light_measurement_fields'] = {'style': ['color'], 'geometry': False}
    node = q['samples'][0]['snapshot']['targets']['target'][0]
    node['computed_style'] = {'color': 'gray'}
    q['members'] += [dict(q['members'][0], member_id='n2', candidate_id='n2')]
    q['samples'][0]['snapshot']['targets']['target'].append(dict(node, candidate_id='n2'))
    return value


class OmissionTests(unittest.TestCase):
    def projected(self):
        return {'members': [{'member_id': x} for x in ('a', 'b', 'c')],
                'states': [{'measurements': [{'member': x, 'style': {'color': 'gray'}} for x in ('a', 'b', 'c', 'context')]}]}

    def detect(self, p=None, a=None, fields=None):
        return light.omitted_members(p or self.projected(), a or answer('FAIL', failed_members=['a']),
                                     fields or {'style': ['color'], 'geometry': False})

    def test_exact_subject_match(self):
        self.assertEqual(self.detect(), {'b': ['a'], 'c': ['a']})

    def test_pass_and_explicit_unresolved_not_rechecked(self):
        self.assertEqual(self.detect(a=answer()), {})
        self.assertEqual(self.detect(a=answer('FAIL', failed_members=['a'], unresolved_members=['b'])), {'c': ['a']})

    def test_missing_or_different_fields_do_not_match(self):
        p = self.projected(); p['states'][0]['measurements'][1]['style'] = {}
        p['states'][0]['measurements'][2]['style']['color'] = 'white'
        self.assertEqual(self.detect(p), {})
        self.assertEqual(self.detect(fields={'style': [], 'geometry': False}), {})

    def test_all_states_and_geometry_must_match(self):
        p = self.projected(); p['states'].append(copy.deepcopy(p['states'][0]))
        p['states'][1]['measurements'] = p['states'][1]['measurements'][:1]
        self.assertEqual(self.detect(p), {})
        self.assertEqual(self.detect(fields={'style': ['color'], 'geometry': True}), {})

    def test_prompt_only_deletes_unsupported_sentence(self):
        self.assertEqual(light.PROMPT, old.PROMPT.replace('Do not infer that other members fail. ', ''))
        self.assertNotIn(light.MEMBER_RETRY, light.PROMPT)

    def test_single_task_retry_keeps_successful_sibling(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = fixture(root); b = task(root, 'R.C2', 'n3')
            calls = []
            def client(prompt, images):
                calls.append(prompt)
                if len(calls) == 1:
                    return reply({'R.C1': answer('FAIL', failed_members=['n1']), 'R.C2': answer()})
                return reply({'R.C1': answer('FAIL', failed_members=['n1', 'n2'])})
            results = light.run_batches([a, b], root, root/'out', cfg(['R.C1', 'R.C2']), client)
            self.assertEqual(len(calls), 2)
            self.assertNotIn(light.MEMBER_RETRY, calls[0])
            self.assertIn(light.MEMBER_RETRY, calls[1])
            self.assertNotIn('R.C2', calls[1])
            self.assertEqual(results['R.C1']['failed_members'], ['n1', 'n2'])
            self.assertEqual(results['R.C2']['verdict'], 'PASS')

    def test_persistent_or_invalid_reply_stops_once_and_keeps_gap(self):
        for bad in (None, 'invalid', 'PASS'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as folder:
                root = Path(folder); a = fixture(root); calls = []
                def client(prompt, images):
                    calls.append(prompt)
                    if len(calls) == 2 and bad == 'invalid': return reply({}, content='bad')
                    if len(calls) == 2 and bad == 'PASS': return reply({'R.C1': answer()})
                    return reply({'R.C1': answer('FAIL', failed_members=['n1'])})
                result = light.run_batches([a], root, root/'out', cfg(['R.C1']), client)['R.C1']
                self.assertEqual(len(calls), 2)
                self.assertEqual(result['verdict'], 'FAIL')
                self.assertEqual(result['failed_members'], ['n1'])
                self.assertIn('n2', result['unresolved_members'])
                self.assertTrue(result['independent_unresolved'])

    def test_local_gate_never_dispatches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); a = fixture(root); a['request']['invoke_status'] = 'MISSING_STATE'
            def client(*args): raise AssertionError('must not dispatch')
            result = light.run_batches([a], root, root/'out', cfg(['R.C1']), client)
            self.assertEqual(result['R.C1']['verdict'], 'UNRESOLVED')

    def test_protocol_release_and_severity_routes(self):
        from scripts.eval_rules_generation.runtime.compact_judge import _light_module
        from scripts.eval_rules_generation.runtime.experiment.light_severity_v1_1 import protocol_prompt
        self.assertIs(_light_module({'judge_protocol': light.PROTOCOL}), light)
        new_prompt, new_sha = protocol_prompt(light.PROTOCOL)
        old_prompt, old_sha = protocol_prompt(old.PROTOCOL)
        # DEC-046: 1.2.1 = unchanged 1.2 severity prompt + frozen truncation anchor only.
        anchor = json.loads((Path(__file__).resolve().parents[2]/'preparation'/'severity_anchors.json').read_text(encoding='utf-8'))
        self.assertEqual(new_prompt, old_prompt + '\n' + anchor['prompt_text'])
        self.assertIn('DEC-046', new_prompt)
        self.assertNotEqual(new_sha, old_sha)
        self.assertNotIn('DEC-046', old_prompt)

    def test_release_identity_and_tamper(self):
        from scripts.eval_rules_generation.runtime.release import light_judge_identity
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); value = cfg(['R.C1'])
            (root/'judge_config.json').write_text(json.dumps(value), encoding='utf-8')
            identity = light_judge_identity(root)
            self.assertEqual(identity['judge_protocol'], light.PROTOCOL)
            self.assertEqual(identity['prompt_sha256'], light.PROMPT_SHA256)
            value['light_measurement_plan']['conditions'][0]['fields']['style'] = []
            (root/'judge_config.json').write_text(json.dumps(value), encoding='utf-8')
            with self.assertRaises(ValueError): light_judge_identity(root)

    def test_merge_apply_severity_and_publication_keep_unresolved_scope(self):
        from scripts.eval_rules_generation.runtime.api_judge import validate_light_answer_v1_2_1, apply_judge
        from scripts.eval_rules_generation.runtime.judge_partitions import merge_answers
        from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
        from scripts.eval_rules_generation.runtime.tests.test_light_judge_v1_2_compatibility import request
        from scripts.eval_rules_generation.runtime.tests.test_light_judge_compatibility import compiled
        from scripts.eval_rules_generation.runtime.tests.test_severity_scoring import POLICY, PUBLICATION
        from scripts.eval_rules_generation.runtime.experiment.light_severity_v1_1 import build_request
        from scripts.eval_rules_generation.runtime.severity import source_contexts
        q = request(); q['judge_protocol'] = light.PROTOCOL
        value = validate_light_answer_v1_2_1(answer('FAIL', failed_members=['node1'], unresolved_members=['node4','node6']), q)
        merged = merge_answers(q, [q], [value])
        row = apply_judge({'evidence_id':'R.C1','requirement_id':'R','condition_id':'C1',
            'mandatory':True,'judge_required':True,'judge_mode':'mandatory','atoms':[],'unresolved_atoms':[]}, merged)
        result = aggregate(compiled(('R.C1',)), [row], [], PUBLICATION, scoring_policy=POLICY)
        self.assertIsNone(result['formal_score'])
        condition = result['requirements'][0]['conditions'][0]
        self.assertTrue(condition['unresolved_details'])
        data = build_request(condition, source_contexts(compiled())['R.C1'], protocol=light.PROTOCOL)
        self.assertEqual(data['failed_members'], ['node1'])
        self.assertTrue(data['independent_unresolved'])


if __name__ == '__main__': unittest.main()
