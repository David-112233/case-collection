"""Unavailable model routing is not retried once per Evidence."""
import unittest
from unittest.mock import patch,Mock
from scripts.eval_rules_generation.runtime.api_judge import BudgetedClient,TransportError

class UnavailableJudge(unittest.TestCase):
    def error(self,status,code):
        exc=RuntimeError('transport');exc.status_code=status
        return TransportError(exc,{'code':code,'message':'unavailable'})

    def test_model_not_found_stops_following_network_calls(self):
        client=BudgetedClient({'max_calls_per_run':10});call=Mock(side_effect=self.error(404,'model_not_found'))
        with patch('scripts.eval_rules_generation.runtime.api_judge.Client',return_value=call):
            for _ in range(3):
                with self.assertRaises(TransportError):client('synthetic',[])
        self.assertEqual(call.call_count,1);self.assertEqual(client.calls,1)

    def test_transient_failure_can_retry(self):
        client=BudgetedClient({'max_calls_per_run':10});call=Mock(side_effect=[self.error(503,'overloaded'),'ok'])
        with patch('scripts.eval_rules_generation.runtime.api_judge.Client',return_value=call):
            with self.assertRaises(TransportError):client('synthetic',[])
            self.assertEqual(client('synthetic',[]),'ok')
        self.assertEqual(call.call_count,2)

if __name__=='__main__':unittest.main()
