import copy,unittest
from scripts.eval_rules_generation.runtime.experiment.clarify_sufficiency import validate,apply_clarification

class SufficiencyClarificationTests(unittest.TestCase):
    def setUp(self):
        self.request={'evidence_id':'R.C','target_state_units':[{'unit_id':'u0','allowed_evidence_refs':['sample:s','asset:a']}],'allowed_evidence_refs':['sample:s','asset:a']}
        self.prior={'evidence_id':'R.C','verdict':'FAIL','reason':'observed failure',
            'coverage':[{'unit_id':'u0','sufficient':False,'reason':'wrong visible pattern','evidence_refs':['asset:a']}],
            'findings':[{'kind':'violation','reason':'wrong visible pattern','evidence_refs':['asset:a']}],
            'independent_unresolved':['wrong visible pattern']}
        self.answer={'evidence_id':'R.C','unit_reviews':[{'unit_id':'u0','sufficient':True,'reason':'enough observation for the existing failure','evidence_refs':['asset:a']}],
            'gap_reviews':[{'gap_id':'g0','classification':'duplicate_observed_violation','reason':'same existing violation','evidence_refs':['asset:a']}]}

    def test_existing_fail_and_findings_are_immutable(self):
        result=apply_clarification(self.prior,validate(self.answer,self.request,self.prior))
        self.assertEqual(result['verdict'],'FAIL');self.assertEqual(result['findings'],self.prior['findings'])
        self.assertEqual(result['independent_unresolved'],[])

    def test_real_typed_limit_cannot_be_erased(self):
        self.prior['independent_unresolved']=[{'type':'FINITE_TEMPORAL_COVERAGE','reason':'unobserved time'}]
        with self.assertRaises(ValueError):validate(self.answer,self.request,self.prior)

    def test_missing_or_foreign_review_is_rejected(self):
        self.answer['unit_reviews'][0]['evidence_refs']=['asset:invented']
        with self.assertRaises(ValueError):validate(self.answer,self.request,self.prior)

if __name__=='__main__':unittest.main()
