import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.eval_rules_generation.preparation.compiler import digest
from scripts.eval_rules_generation.preparation.multi_case.environment_review import environment_gaps
from scripts.eval_rules_generation.preparation.multi_case.handoff import judge_handoff
from scripts.eval_rules_generation.preparation.multi_case.storage import save_json


class EnvironmentReview(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.out = Path(self.folder.name)
        self.plan = {'case_id':'case-109-T5', 'scenarios':{}, 'state_templates':{},
                     'conditions':[{'evidence_id':e,'required_states':[]} for e in ['DR-01.C3','SR-01.C1']]}
        self.packet = {'case_id':self.plan['case_id'], 'subject':{'subject_kind':'gt_diagnostic','output_sha256':'gt'},
                       'plan_sha256':'plan','samples':[], 'collector_status':'CAPTURE_COMPLETED',
                       'conditions':[{'evidence_id':e,'capture_status':'CAPTURED','capture_gaps':[]}
                                     for e in ['DR-01.C3','SR-01.C1']]}
        save_json(self.out/'evidence_packet.json',self.packet)
        self.gap = {'id':'hidden-scrollbars','reason':'Observed browser launch flag hides native target',
                    'affected_evidence':['DR-01.C3'],'evaluator_side':True}
        self.review = {'contract_version':'acquisition-environment-review/1.0',
                       'case_id':self.plan['case_id'],'subject':self.packet['subject'],
                       'plan_sha256':'plan','packet_sha256':digest(self.out/'evidence_packet.json'),
                       'environment_gaps':[self.gap]}

    def write(self):
        save_json(self.out/'collection_environment_review.json',self.review)

    def test_optional_review_has_no_effect(self):
        self.assertEqual(environment_gaps(self.plan,self.packet,self.out),[])

    def test_review_keeps_explicit_evaluator_cause_and_scope(self):
        self.write()
        self.assertEqual(environment_gaps(self.plan,self.packet,self.out),[self.gap])

    def test_other_subject_plan_or_raw_packet_is_rejected(self):
        for field in ['case_id','subject','plan_sha256','packet_sha256']:
            with self.subTest(field=field):
                changed = copy.deepcopy(self.review)
                changed[field] = 'other'
                save_json(self.out/'collection_environment_review.json',changed)
                with self.assertRaises(ValueError):environment_gaps(self.plan,self.packet,self.out)

    def test_unknown_scope_or_model_verdict_is_rejected(self):
        for change in [{'affected_evidence':['DR-99.C1']},{'affected_evidence':[]},
                       {'evaluator_side':False},{'verdict':'FAIL'}]:
            with self.subTest(change=change):
                changed = copy.deepcopy(self.review)
                changed['environment_gaps'][0].update(change)
                save_json(self.out/'collection_environment_review.json',changed)
                with self.assertRaises(ValueError):environment_gaps(self.plan,self.packet,self.out)

    def test_only_affected_evidence_blocks_judge_and_raw_packet_stays_unchanged(self):
        self.write()
        raw_before=(self.out/'evidence_packet.json').read_bytes()
        packet_before=copy.deepcopy(self.packet)
        def original(*args):return {'invoke_status':'READY_FOR_SUFFICIENCY_VALIDATION','samples':[]}
        with patch('scripts.eval_rules_generation.preparation.multi_case.handoff.original_judge_handoff',side_effect=original):
            affected=judge_handoff(self.plan,self.packet,'DR-01.C3',self.out)
            other=judge_handoff(self.plan,self.packet,'SR-01.C1',self.out)
        self.assertEqual(affected['invoke_status'],'BLOCKED_EVALUATOR_ENVIRONMENT')
        self.assertEqual(affected['evaluator_environment_gaps'],[self.gap])
        self.assertNotIn('verdict',affected)
        self.assertEqual(other['invoke_status'],'READY_FOR_SUFFICIENCY_VALIDATION')
        self.assertEqual(other['evaluator_environment_gaps'],[])
        self.assertEqual(self.packet,packet_before)
        self.assertEqual((self.out/'evidence_packet.json').read_bytes(),raw_before)


if __name__=='__main__':unittest.main()
