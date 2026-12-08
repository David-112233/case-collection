import unittest
from scripts.eval_rules_generation.preparation.multi_case.plan import auxiliary_contexts
class AuxiliaryContextsTests(unittest.TestCase):
    def test_existing_contexts_remain_separate(self):
        targets={'nav':{},'destination':{}}
        self.assertEqual(auxiliary_contexts({'sampling':{'auxiliary_context_targets_by_evidence':{'DR-12.C1':['destination']}}},{'targets':targets},['DR-12.C1']),{'DR-12.C1':['destination']})
    def test_no_mapping_is_backward_compatible(self):
        self.assertEqual(auxiliary_contexts({}, {'targets':{}}, []), {})
    def test_unknown_evidence_rejected(self):
        with self.assertRaises(ValueError):auxiliary_contexts({'sampling':{'auxiliary_context_targets_by_evidence':{'invented':['nav']}}},{'targets':{'nav':{}}},['DR-12.C1'])
    def test_unknown_duplicate_or_malformed_target_rejected(self):
        for targets in [['missing'],['nav','nav'],'nav',[{}]]:
            with self.subTest(targets=targets),self.assertRaises(ValueError):
                auxiliary_contexts({'sampling':{'auxiliary_context_targets_by_evidence':{'DR-12.C1':targets}}},{'targets':{'nav':{}}},['DR-12.C1'])
if __name__=='__main__':unittest.main()
