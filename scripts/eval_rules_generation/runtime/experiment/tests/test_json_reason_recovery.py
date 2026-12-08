import json
import unittest

from scripts.eval_rules_generation.runtime.experiment.json_reason_recovery import recover_reason
from scripts.eval_rules_generation.runtime.experiment.severity import build_request
from scripts.eval_rules_generation.runtime.experiment.tests.test_severity_report import row,response


class ReasonRecoveryTests(unittest.TestCase):
    def request(self):
        return build_request(row(),{'requirement_id':'S','source_condition':'Synthetic original condition.'})

    def test_escape_only_reason_recovery_preserves_text_numbers_and_refs(self):
        value=json.loads(response()['content']);value['reason']='A "quoted" local detail remains visible.'
        raw=json.dumps(value).replace('\\"','"')
        recovered=recover_reason(raw,self.request())
        self.assertEqual(recovered['validated_answer'],value)
        self.assertEqual(recovered['inserted_escape_count'],2)
        self.assertEqual(json.loads(recovered['repaired_content']),value)
        self.assertTrue(recovered['reason_character_content_unchanged'])

    def test_ambiguous_reason_boundary_is_rejected(self):
        value=json.loads(response()['content'])
        value['reason']='A quoted fragment ", "evidence_refs": [] and another "quote".'
        raw=json.dumps(value).replace('\\"','"')
        with self.assertRaisesRegex(ValueError,'boundaries are not unique'):
            recover_reason(raw,self.request())


if __name__=='__main__':unittest.main()
