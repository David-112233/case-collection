import unittest
from scripts.eval_rules_generation.runtime.experiment.complete_source_boundaries import needs_boundary_completion

class SourceBoundaryTests(unittest.TestCase):
    def test_only_actual_unresolved_owner_confusion(self):
        condition={'source_check':'保留完整装饰条件；其指定红色只由 SR-05 判定'}
        row={'judge_result':{'verdict':'UNRESOLVED','reason':'缺少 SR-05 已判定的证据'}}
        self.assertTrue(needs_boundary_completion(condition,row))
        row['judge_result']['verdict']='FAIL'
        self.assertFalse(needs_boundary_completion(condition,row))
        row['judge_result']={'verdict':'UNRESOLVED','reason':'target image missing'}
        self.assertFalse(needs_boundary_completion(condition,row))

if __name__=='__main__':unittest.main()
