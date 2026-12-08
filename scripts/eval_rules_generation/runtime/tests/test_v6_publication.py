"""v6 publication does not impersonate human acceptance or skip GT validation."""
import unittest
from unittest.mock import patch
from scripts.eval_rules_generation.runtime import release

class V6Publication(unittest.TestCase):
    def ready(self, **changes):
        record={'bundle_id':'b','technical_status':'PASS','gt_status':'PASS','mandatory_unresolved':0,**changes}
        with patch.object(release,'sha',return_value='s'),patch.object(release,'read',return_value=record),patch('scripts.eval_rules_generation.runtime.validation_record.verified_gt',return_value=record['gt_status']=='PASS' and record['mandatory_unresolved']==0):
            return release.readiness('b',{'validation':{'path':'test.json','sha256':'s'}},'v6')

    def test_no_human_agreement_or_acceptance_required(self):
        result=self.ready()
        self.assertEqual(set(result),release.V6_CHECK_KEYS)
        self.assertTrue(all(result.values()))

    def test_missing_validation_is_not_ready(self):
        self.assertFalse(all(release.readiness('b',{},'v6').values()))

    def test_handwritten_gt_pass_without_evidence_rejected(self):
        record={'bundle_id':'b','technical_status':'PASS','gt_status':'PASS','mandatory_unresolved':0}
        with patch.object(release,'sha',return_value='s'),patch.object(release,'read',return_value=record):
            with self.assertRaisesRegex(ValueError,'GT PASS requires'):
                release.readiness('b',{'validation':{'path':'test.json','sha256':'s'}},'v6')

    def test_gt_failure_unresolved_and_technical_failure_block(self):
        for change in ({'gt_status':'FAIL'},{'mandatory_unresolved':1},{'technical_status':'FAIL'}):
            with self.subTest(change=change):self.assertFalse(all(self.ready(**change).values()))

    def test_other_bundle_validation_rejected(self):
        with self.assertRaisesRegex(ValueError,'another code/config bundle'):
            self.ready(bundle_id='other')

    def test_legacy_checks_remain_legacy(self):
        self.assertEqual(set(release.readiness('b',{})),release.CHECK_KEYS)

if __name__=='__main__':unittest.main()
