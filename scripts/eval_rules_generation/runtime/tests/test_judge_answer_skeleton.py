"""Narrow regression checks for the four saved GT response-contract failures."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.api_judge import validate_answer,validation_retry_feedback,judge_single
from scripts.eval_rules_generation.runtime.common import ROOT,read,sha
from scripts.eval_rules_generation.runtime.judge_answer_skeleton import add_answer_skeleton
from scripts.eval_rules_generation.runtime.tests.test_judge_release import request,response

BASE=ROOT/'cases/case-004-T2/evaluation_runtime/validation'


def saved(batch,evidence,part):
    path=BASE/batch/'judge'/evidence/f'part-{part:03d}'
    return read(path/'request.json'),path


class AnswerSkeletonTests(unittest.TestCase):
    def test_template_does_not_fill_judgments_or_modify_criterion(self):
        original=request();original['criterion']={'source_condition':'Synthetic fixed condition.'}
        q=add_answer_skeleton(copy.deepcopy(original))
        self.assertEqual(q['criterion'],original['criterion'])
        self.assertIsNone(q['answer_skeleton']['verdict'])
        self.assertIsNone(q['answer_skeleton']['member_results'][0]['verdict'])
        self.assertIsNone(q['answer_skeleton']['sample_reviews'][0]['sufficient'])
        self.assertEqual(q['answer_skeleton']['member_results'][0]['sample_ids'],['s1'])
        self.assertEqual(q['citation_guide']['required_citations'][0]['complete_view_choices'],[{'sample_id':'s1','asset_ids':['a1']}])
        self.assertEqual(validate_answer(response(),q)['verdict'],'PASS')

    def test_clipped_cards_receive_complete_alternatives_only(self):
        q,_=saved('judge_remaining_01','SR-27.C5',1);add_answer_skeleton(q)
        unit=next(u for u in q['citation_guide']['required_citations'] if u.get('candidate_id')=='m00063')
        aids={aid for choice in unit['complete_view_choices'] for aid in choice['asset_ids']}
        self.assertNotIn('a00075',aids)
        self.assertTrue(aids&{'a00120','a00095'})

    def test_card_children_are_context_not_report_rows(self):
        q,path=saved('judge_roles_01','SR-32.C3',2);add_answer_skeleton(q)
        rows=q['answer_skeleton']['member_results']
        self.assertEqual([(r['target'],r['candidate_id']) for r in rows],[('cards','m00051')])
        children=[n for s in q['samples'] for k,ns in s['snapshot']['targets'].items() if k in {'cards.title','cards.image','cards.link'} for n in ns]
        self.assertTrue(children)
        self.assertTrue(all(n['judge_role']=='context_only' for n in children))
        bad=json.loads(read(path/'attempt-01.json')['content'])
        feedback=validation_retry_feedback(ValueError('Judge omitted/duplicated/invented member'),q,bad)
        self.assertIn('unexpected_members',feedback)
        self.assertIn('m00051',feedback)

    def test_hover_guide_lists_every_original_phase_and_feedback_names_gap(self):
        q,path=saved('judge_remaining_01','DR-01.C4',6);add_answer_skeleton(q)
        units=q['citation_guide']['required_citations']
        self.assertEqual({u['required_state'] for u in units},set(q['required_states']))
        self.assertTrue(all(u['complete_view_choices'] for u in units))
        bad=json.loads(read(path/'attempt-01.json')['content'])
        feedback=validation_retry_feedback(ValueError('member verdict omits a declared required state/choice/cycle'),q,bad)
        self.assertIn('hover_entered_stable[*]',feedback)
        self.assertIn('s0060',feedback)

    def test_original_rejected_replies_still_rejected_with_same_cause(self):
        count=0
        for batch,evidence in [('judge_remaining_01','SR-27.C5'),('judge_roles_01','SR-32.C3'),
                               ('judge_remaining_01','DR-01.C3'),('judge_remaining_01','DR-01.C4')]:
            for attempt in sorted((BASE/batch/'judge'/evidence).glob('part-*/attempt-*.json')):
                record=read(attempt)
                if record.get('validation')!='UNRESOLVED':continue
                q=add_answer_skeleton(read(attempt.parent/'request.json'))
                with self.subTest(path=str(attempt)):
                    try:validate_answer(json.loads(record['content']),q)
                    except ValueError as exc:
                        self.assertEqual(type(exc).__name__,record['error']['error_type'])
                        self.assertEqual(str(exc),record['error']['reason'])
                    else:self.fail('An originally rejected reply was accepted.')
                count+=1
        self.assertGreater(count,0)

    def test_live_request_and_retry_include_guides_with_mock_transport(self):
        with tempfile.TemporaryDirectory() as folder:
            directory=Path(folder);image=directory/'image.png';image.write_bytes(b'TEST IMAGE PAYLOAD')
            q=request();q.update(criterion={},invoke_status='READY_FOR_SUFFICIENCY_VALIDATION')
            q['assets'][0].update(path='image.png',sha256=sha(image))
            config={'model':'TEST','max_calls_per_run':4,'max_attempts':2,'max_images':5,'max_request_characters':100000}
            prompts=[]
            def call(prompt,images):
                prompts.append(prompt)
                answer=response()
                if len(prompts)==1:answer['member_results'][0]['candidate_id']='wrong'
                return {'content':json.dumps(answer),'model':'TEST','finish_reason':'stop'}
            result=judge_single(q,{'required_states':['static'],'atoms':[]},directory,directory/'out',config,call)
            self.assertEqual(result['verdict'],'PASS')
            self.assertEqual(len(prompts),2)
            self.assertIn('answer_skeleton',prompts[0])
            self.assertIn('CONTRACT_REPAIR_DETAILS',prompts[1])
            self.assertIn('wrong',prompts[1])


if __name__=='__main__':unittest.main()
