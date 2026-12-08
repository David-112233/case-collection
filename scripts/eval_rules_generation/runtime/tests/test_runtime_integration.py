"""Boundary checks for shared orchestration; no model submissions or live API."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.api_judge import BudgetedClient, BudgetExhausted


class CallBudget(unittest.TestCase):
    def test_parallel_partitions_share_one_network_budget(self):
        calls=[]
        config={'max_calls_per_run':3}
        client=BudgetedClient(config)
        def attempt(_):
            try:
                return client('frozen criterion', [])
            except BudgetExhausted:
                return 'BUDGET_EXHAUSTED'
        with patch('scripts.eval_rules_generation.runtime.api_judge.Client') as factory:
            factory.return_value.side_effect=lambda *args: calls.append(args) or 'REPLY'
            with ThreadPoolExecutor(max_workers=4) as pool:
                results=list(pool.map(attempt,range(12)))
        self.assertEqual(results.count('REPLY'),3)
        self.assertEqual(results.count('BUDGET_EXHAUSTED'),9)
        self.assertEqual(len(calls),3)
        self.assertEqual(client.calls,3)

    def test_failed_transport_still_consumes_attempt_budget(self):
        client=BudgetedClient({'max_calls_per_run':1})
        with patch('scripts.eval_rules_generation.runtime.api_judge.Client') as factory:
            factory.return_value.side_effect=RuntimeError('simulated transport')
            with self.assertRaises(RuntimeError):client('frozen criterion', [])
            with self.assertRaises(BudgetExhausted):client('frozen criterion', [])
            self.assertEqual(factory.call_count,1)


if __name__=='__main__':
    unittest.main()
