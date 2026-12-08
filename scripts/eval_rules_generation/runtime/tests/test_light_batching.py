import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import light_batching as batching
from scripts.eval_rules_generation.runtime.common import read
from scripts.eval_rules_generation.runtime.cost_control import CostClient


def fixture():
    conditions = [{'evidence_id': 'R.C' + str(i)} for i in range(1, 9)]
    groups = {'case_id': 'fixture', 'groups': [
        {'group_id': 'G1', 'basis': {'capture_family': 'same_region_initial_static'},
         'evidence_ids': ['R.C1', 'R.C2', 'R.C3']},
        {'group_id': 'G2', 'basis': {'capture_family': 'same_region_initial_static'},
         'evidence_ids': ['R.C4', 'R.C5', 'R.C6', 'R.C7', 'R.C8']}]}
    plan = batching.build_plan(conditions, groups, {'batch_max_tasks': 5})
    tasks = [{'evidence_id': c['evidence_id'], 'task_id': c['evidence_id']} for c in conditions]
    return plan, tasks


class FixedLightBatchTests(unittest.TestCase):
    def test_groups_share_request_without_output_input(self):
        plan, _ = fixture()
        self.assertEqual(plan['batches'][0]['group_ids'], ['G1', 'G2'])
        self.assertEqual(plan['batches'][0]['evidence_ids'], ['R.C1', 'R.C2', 'R.C3', 'R.C4'])

    def test_filtering_does_not_repack_or_reorder(self):
        plan, tasks = fixture()
        with patch.object(batching, 'fits', return_value=True):
            result = batching.make_batches([tasks[6], tasks[0], tasks[4]], {'light_batch_plan': plan})
        self.assertEqual([[t['task_id'] for t in b] for b in result], [['R.C1'], ['R.C5', 'R.C7']])

    def test_runtime_split_is_consecutive_with_parent_identity(self):
        plan, tasks = fixture()
        with patch.object(batching, 'fits', side_effect=lambda ts, cfg: len(ts) <= 3):
            result = batching.make_batches(tasks, {'light_batch_plan': plan})
        self.assertEqual([len(b) for b in result], [3, 1, 3, 1])
        self.assertEqual(result[1][0]['fixed_batch_id'], 'B001')

    def test_unknown_duplicate_oversize_and_plan_drift_rejected(self):
        plan, tasks = fixture()
        with self.assertRaises(ValueError):
            batching.make_batches(tasks + [tasks[0]], {'light_batch_plan': plan})
        with self.assertRaises(ValueError):
            batching.make_batches([{'task_id':'X', 'evidence_id':'X'}], {'light_batch_plan':plan})
        with patch.object(batching, 'fits', return_value=False), self.assertRaises(ValueError):
            batching.make_batches(tasks, {'light_batch_plan':plan})
        with self.assertRaises(ValueError):
            batching.load_plan({'light_batch_plan':plan, 'batch_max_tasks':6})
        modified = copy.deepcopy(plan); modified['batches'][0]['evidence_ids'].reverse()
        with self.assertRaises(ValueError):
            batching.load_plan({'light_batch_plan':modified})

    def test_plan_limits_apply_without_duplicate_config_values(self):
        plan, _ = fixture()
        effective = batching.effective_config({'light_batch_plan': plan})
        self.assertEqual(effective['batch_max_tasks'], 5)
        self.assertEqual(effective['batch_max_characters'], plan['limits']['batch_max_characters'])

    def test_relative_plan_is_repository_relative(self):
        plan, _ = fixture()
        with patch.object(batching, 'read', return_value=plan) as read_plan:
            self.assertEqual(batching.load_plan({'light_batch_plan':'config/table.json'}), plan)
        self.assertEqual(read_plan.call_args.args[0], batching.ROOT/'config/table.json')


class OrderedContentTests(unittest.TestCase):
    def test_diagnostic_override_creates_one_shared_budget_client(self):
        from scripts.eval_rules_generation.runtime import evaluate
        plan, _ = fixture()
        config={'enabled':False, 'judge_protocol':'light-judge/1.0', 'budget_cny':2.5,
                'light_batch_plan':plan}
        release={'paths':{'case':'fixture/case','preparation':'fixture/prep','runtime':'fixture/runtime'}}
        def read_config(path):
            return config if Path(path).name=='judge_config.json' else {}
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(evaluate.releases,'validate',return_value=release), \
             patch.object(evaluate,'read',side_effect=read_config), \
             patch.object(evaluate,'subject_identity',side_effect=ValueError('stop before collection')), \
             patch('scripts.eval_rules_generation.runtime.cost_control.CostClient') as client:
            evaluate.run(Path(tmp)/'release.json',Path(tmp)/'run',api_diagnostic=True)
            client.assert_called_once()
            self.assertTrue(client.call_args.args[0]['enabled'])
            self.assertEqual(client.call_args.args[0]['budget_cny'],2.5)
            self.assertEqual(client.call_args.args[0]['max_output_tokens'],plan['limits']['max_output_tokens'])
            client.return_value.close.assert_called_once()

    def test_content_order_reaches_transport_and_budget_is_accounted(self):
        config = {'model':'qwen3.8-max', 'accepted_response_models':['qwen3.8-max'],
                  'enabled':True, 'max_output_tokens':1000, 'budget_cny':2}
        content = [{'type':'text','text':'fixed'},
                   {'type':'image_url','image_url':{'url':'data:image/png;base64,c3ludGhldGlj'}},
                   {'type':'text','text':'batch tail'}]
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp)/'budget.json'; received = []
            def send(blocks):
                self.assertEqual(read(ledger)['attempts'][0]['status'], 'RESERVED')
                received.append(blocks)
                return {'model':'qwen3.8-max', 'usage':{'prompt_tokens':100,'completion_tokens':50}}
            client = CostClient(config, ledger, send)
            try:
                self.assertTrue(client.affordable_content(content, 500))
                client.request_content(content, 500)
                self.assertEqual(received, [content])
                self.assertAlmostEqual(client.state['settled_cny'], .003)
                self.assertIn('content_sha256', client.state['attempts'][0])
                self.assertNotIn('c3ludGhldGlj', ledger.read_text('utf8'))
            finally:
                client.close()


if __name__ == '__main__':
    unittest.main()
