import unittest
from scripts.eval_rules_generation.runtime.experiment.complete_paint import validate


class PaintCertificateTests(unittest.TestCase):
    def setUp(self):
        self.request={'evidence_id':'R.C','observations':[{'sample_id':'s','candidate_id':'c','allowed_evidence_refs':['sample:s','asset:a']}]}
        self.answer={'evidence_id':'R.C','observations':[{'sample_id':'s','candidate_id':'c','direct_style_reliable':True,'reason':'observed direct region','evidence_refs':['asset:a']}]}

    def test_actual_image_and_exact_member_state_required(self):
        self.assertEqual(validate(self.answer,self.request),self.answer)
        self.answer['observations'][0]['evidence_refs']=['sample:s']
        with self.assertRaises(ValueError):validate(self.answer,self.request)

    def test_unknown_is_not_truthy_or_dropped(self):
        self.answer['observations'][0]['direct_style_reliable']=None
        self.assertIsNone(validate(self.answer,self.request)['observations'][0]['direct_style_reliable'])
        self.answer['observations']=[]
        with self.assertRaises(ValueError):validate(self.answer,self.request)


if __name__=='__main__':unittest.main()
