"""Offline Windows rename contention and fail-before-send accounting tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from scripts.eval_rules_generation.runtime import cost_control as c


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        (c.ROOT/'.tmp').mkdir(exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=c.ROOT/'.tmp');self.addCleanup(self.tmp.cleanup)
        self.ledger=Path(self.tmp.name)/'ledger.json'
        self.cfg={'model':'qwen3.8-max','accepted_response_models':['qwen3.8-max'],
                  'enabled':True,'budget_cny':3,'max_output_tokens':500}
        self.transport=Mock(return_value={'content':'{}','model':'qwen3.8-max','request_id':'offline',
                              'usage':{'prompt_tokens':10,'completion_tokens':2},'finish_reason':'stop'})
        self.client=c.CostClient(self.cfg,self.ledger,self.transport);self.addCleanup(self.client.close)

    def test_transient_rename_failure_retries_and_sends_once(self):
        replace=c.os.replace; failures=[True,True]
        def transient(src,dst):
            if failures:failures.pop();raise PermissionError('synthetic sharing violation')
            return replace(src,dst)
        with patch.object(c.os,'replace',side_effect=transient) as renamed,patch.object(c.time,'sleep') as sleep:
            self.client('test',[])
        self.assertEqual(renamed.call_count,4);self.assertEqual(sleep.call_count,2)
        self.transport.assert_called_once();self.assertEqual(self.client.state['attempts'][0]['status'],'SETTLED')

    def test_permanent_reservation_failure_never_sends_or_reuses_prior_dispatch_flag(self):
        self.client.dispatched=True
        before=self.ledger.read_bytes()
        with patch.object(c.os,'replace',side_effect=PermissionError('synthetic')) as renamed,patch.object(c.time,'sleep'):
            with self.assertRaises(PermissionError):self.client('test',[])
        self.assertEqual(renamed.call_count,5);self.transport.assert_not_called()
        self.assertTrue(self.client.halted);self.assertFalse(self.client.dispatched)
        self.assertEqual(self.client.state['attempts'][0]['status'],'NOT_SENT')
        self.assertEqual(self.client.state['unknown_reserved_cny'],0)
        self.assertEqual(self.ledger.read_bytes(),before)
        self.client.save()
        self.assertEqual(json.loads(self.ledger.read_text('utf8'))['attempts'][0]['status'],'NOT_SENT')

    def test_post_response_save_failure_keeps_known_cost_not_double_hold(self):
        replace=c.os.replace; calls=0
        def fail_after_reserve(src,dst):
            nonlocal calls
            calls+=1
            if calls>1:raise PermissionError('synthetic')
            return replace(src,dst)
        with patch.object(c.os,'replace',side_effect=fail_after_reserve),patch.object(c.time,'sleep'):
            with self.assertRaises(PermissionError):self.client('test',[])
        self.transport.assert_called_once();self.assertTrue(self.client.halted)
        row=self.client.state['attempts'][0]
        self.assertEqual(row['status'],'SETTLED');self.assertEqual(row['cost_cny'],.000192)
        self.assertEqual(self.client.state['unknown_reserved_cny'],0)
        # Old on-disk hold remains conservative until a later save succeeds.
        self.assertEqual(json.loads(self.ledger.read_text('utf8'))['attempts'][0]['status'],'RESERVED')
        self.client.save()
        disk=json.loads(self.ledger.read_text('utf8'))
        self.assertEqual(disk['settled_cny'],.000192);self.assertEqual(disk['unknown_reserved_cny'],0)

    def test_non_permission_error_is_not_retried_or_sent(self):
        with patch.object(c.os,'replace',side_effect=OSError('synthetic')) as renamed,patch.object(c.time,'sleep') as sleep:
            with self.assertRaises(OSError):self.client('test',[])
        self.assertEqual(renamed.call_count,1);sleep.assert_not_called();self.transport.assert_not_called()


if __name__=='__main__':unittest.main()
