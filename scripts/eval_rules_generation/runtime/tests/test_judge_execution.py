import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.eval_rules_generation.runtime import judge_execution as j
from scripts.eval_rules_generation.runtime.api_judge import retryable_image_transport

class ParallelJudge(unittest.TestCase):
    def config(self,**values):
        return {'enabled':False,'parallel_evidence_workers':4,'max_attempts':4,'max_calls_per_run':100,**values}
    def rows(self):return [{'evidence_id':str(i),'judge_required':i!=2,'verdict':'UNRESOLVED'} for i in range(5)]
    def test_parallel_requests_keep_source_order_and_determinate_rows(self):
        barrier=threading.Barrier(4)
        def judge(plan,packet,eid,*args,**kwargs):
            barrier.wait(timeout=5);return {'verdict':'FAIL' if eid=='3' else 'PASS'}
        with patch.object(j,'judge',side_effect=judge),patch.object(j,'apply_judge',side_effect=lambda row,result:{**row,**result}):
            rows,meta=j.execute({}, {},self.rows(),Path('.'),Path('.'),self.config())
        self.assertEqual([r['evidence_id'] for r in rows],['0','1','2','3','4'])
        self.assertEqual([r['verdict'] for r in rows],['PASS','PASS','UNRESOLVED','FAIL','PASS'])
        self.assertEqual(meta['evidence_requests'],4)
    def test_evidence_limit_is_deterministic(self):
        with patch.object(j,'judge',return_value={}) as call,patch.object(j,'apply_judge',side_effect=lambda row,result:row):
            rows,meta=j.execute({}, {},self.rows(),Path('.'),Path('.'),self.config(),2)
        self.assertEqual(sorted(c.args[2] for c in call.call_args_list),['0','1'])
        self.assertEqual(meta['evidence_requests'],2)
    def test_invalid_workers_rejected(self):
        for n in [0,9,True,'4']:
            with self.assertRaises(ValueError):j.execute({}, {},[],Path('.'),Path('.'),self.config(parallel_evidence_workers=n))
    def test_duplicate_ids_rejected_before_execution(self):
        with self.assertRaises(ValueError):j.execute({}, {},[self.rows()[0]]*2,Path('.'),Path('.'),self.config())
    def test_narrow_bounded_transport_retry_only(self):
        err={'status_code':400,'provider_error':{'code':'invalid_parameter_error','message':'The provided URL does not appear to be valid. Ensure it is correctly formatted.'}}
        self.assertTrue(retryable_image_transport(err,{'retry_transient_image_url_error':True}))
        self.assertFalse(retryable_image_transport(err,{}))
        self.assertFalse(retryable_image_transport({**err,'status_code':403},{'retry_transient_image_url_error':True}))
        self.assertFalse(retryable_image_transport({'status_code':400,'provider_error':{'code':'invalid_parameter_error','message':'Wrong API parameter'}},{'retry_transient_image_url_error':True}))

if __name__=='__main__':unittest.main()
