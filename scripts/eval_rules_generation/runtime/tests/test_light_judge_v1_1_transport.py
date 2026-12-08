"""No-network checks for 1.1 schema dispatch, accounting and protocol isolation."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_batching
from scripts.eval_rules_generation.runtime.common import fingerprint
from scripts.eval_rules_generation.runtime.cost_control import CostClient, reservation


def config(**updates):
    return {'model': 'qwen3.8-max', 'accepted_response_models': ['qwen3.8-max'],
            'enabled': True, 'budget_cny': 3, 'max_output_tokens': 500,
            'timeout_seconds': 5, **updates}


def reply():
    return {'model': 'qwen3.8-max', 'content': '{}',
            'usage': {'prompt_tokens': 20, 'completion_tokens': 2}}


SCHEMA = {'type': 'json_schema', 'json_schema': {
    'name': 'light_answers', 'strict': True,
    'schema': {'type': 'object', 'properties': {'answers': {'type': 'object'}},
               'required': ['answers'], 'additionalProperties': False}}}


class LightTransportTests(unittest.TestCase):
    def test_schema_preserves_content_order_and_reserves_schema_tokens(self):
        content = [{'type': 'text', 'text': 'fixed instructions'},
                   {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,AAAA'}},
                   {'type': 'text', 'text': 'task facts\nanswer format'}]
        captured = []
        def send(actual, *, response_format):
            captured.append((actual, response_format))
            return reply()
        cfg = config(structured_output='json_schema', supports_json_schema=True)
        with tempfile.TemporaryDirectory() as tmp:
            client = CostClient(cfg, Path(tmp) / 'ledger.json', send)
            try:
                client.request_content(content, response_format=SCHEMA)
                row = client.state['attempts'][0]
                text = 'fixed instructions\ntask facts\nanswer format'
                schema_text = '\nRESPONSE_FORMAT\n' + json.dumps(SCHEMA, ensure_ascii=False, separators=(',', ':'))
                self.assertEqual(row['reserved_cny'], reservation(text + schema_text, [content[1]['image_url']['url']], cfg))
                self.assertEqual(row['prompt_sha256'], fingerprint(text))
                self.assertEqual(row['response_format_sha256'], fingerprint(SCHEMA))
                self.assertEqual(row['content_sha256'], fingerprint(content))
                self.assertEqual(captured, [(content, SCHEMA)])
            finally:
                client.close()

    def test_undeclared_schema_rejected_before_dispatch_or_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = CostClient(config(), Path(tmp) / 'ledger.json', lambda *_: self.fail('No send'))
            try:
                with self.assertRaisesRegex(ValueError, 'explicitly configured'):
                    client.request_content([{'type': 'text', 'text': 'data'}], response_format=SCHEMA)
                self.assertEqual(client.state['attempts'], [])
                self.assertEqual(client.calls, 0)
                self.assertFalse(client.halted)
            finally:
                client.close()

    def test_json_object_keeps_legacy_transport_signature(self):
        content = [{'type': 'text', 'text': 'task'}]
        captured = []
        def send(actual):
            captured.append(actual)
            return reply()
        with tempfile.TemporaryDirectory() as tmp:
            client = CostClient(config(), Path(tmp) / 'ledger.json', send)
            try:
                client.request_content(content)
                client.request_content(content, response_format={'type': 'json_object'})
                self.assertEqual(captured, [content, content])
                rows = client.state['attempts']
                self.assertEqual(rows[0]['reserved_cny'], rows[1]['reserved_cny'])
                self.assertNotIn('response_format_sha256', rows[0])
                self.assertEqual(rows[1]['response_format_type'], 'json_object')
            finally:
                client.close()

    def test_affordability_includes_schema_overhead(self):
        content = [{'type': 'text', 'text': 'task'}]
        cfg = config(structured_output='json_schema', supports_json_schema=True)
        plain = reservation('task', [], cfg)
        cfg['budget_cny'] = plain + 0.000001
        with tempfile.TemporaryDirectory() as tmp:
            client = CostClient(cfg, Path(tmp) / 'ledger.json', lambda *_: self.fail('No send'))
            try:
                self.assertTrue(client.affordable_content(content))
                self.assertFalse(client.affordable_content(content, response_format=SCHEMA))
            finally:
                client.close()

    def test_batch_plan_cannot_cross_protocol_boundary(self):
        conditions = [{'evidence_id': 'SR-01.C1'}]
        groups = {'groups': [{'group_id': 'G1', 'basis': {'capture_family': 'same_region_initial_static'},
                              'evidence_ids': ['SR-01.C1']}]}
        old = light_batching.build_plan(conditions, groups)
        new = light_batching.build_plan(conditions, groups, protocol='light-judge/1.1')
        self.assertEqual(new['version'], 'light-judge-batch-plan/1.1')
        self.assertEqual(light_batching.effective_config({'light_batch_plan': new})['judge_protocol'], 'light-judge/1.1')
        with self.assertRaisesRegex(ValueError, 'differs'):
            light_batching.load_plan({'light_batch_plan': old, 'judge_protocol': 'light-judge/1.1'})


if __name__ == '__main__':
    unittest.main()
