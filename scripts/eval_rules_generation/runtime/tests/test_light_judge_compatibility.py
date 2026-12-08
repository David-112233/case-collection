"""Light protocol integration with legacy structures and unchanged DEC-038 scoring."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.api_judge import validate_light_answer, apply_judge, unresolved
from scripts.eval_rules_generation.runtime.judge_partitions import merge_answers
from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
from scripts.eval_rules_generation.runtime.severity import grade
from scripts.eval_rules_generation.runtime.experiment.severity import build_request, grade_failed_evidence
from scripts.eval_rules_generation.runtime.release import light_judge_identity
from scripts.eval_rules_generation.runtime.tests.test_severity_scoring import POLICY, PUBLICATION

PROTOCOL='light-judge/1.0'


def request(eid='R.C1'):
    return {'evidence_id':eid,'judge_protocol':PROTOCOL,'criterion':{'source_condition':'Frozen exact condition'},
            'members':[{'member_id':'m1','candidate_id':'node1','target':'items'},
                       {'member_id':'m2','candidate_id':'node2','target':'items'}]}


def answer(verdict='PASS', failed=None, unknown=None):
    return {'verdict':verdict,'reason':'Concrete observed result.',
            'failed_members':failed or [],'unresolved_members':unknown or []}


def judged_row(eid='R.C1', verdict='FAIL'):
    rid,cid=eid.split('.')
    row={'evidence_id':eid,'requirement_id':rid,'condition_id':cid,'mandatory':True,
         'judge_required':True,'judge_mode':'mandatory','atoms':[], 'unresolved_atoms':[]}
    return apply_judge(row,validate_light_answer(answer(verdict,['m1'] if verdict=='FAIL' else []),request(eid)))


def compiled(ids=('R.C1','R.C2')):
    reqs={}
    for eid in ids:
        rid,cid=eid.split('.')
        reqs.setdefault(rid,{'id':rid,'dimension':'static','description':'Frozen requirement','conditions':[]})['conditions'].append(
            {'id':cid,'mandatory':True,'source_check':'Frozen exact condition','assertions':[], 'judge':{'mode':'mandatory'}})
    return {'case_id':'test','quality_gate':[],'requirements':list(reqs.values())}


class LightCompatibilityTests(unittest.TestCase):
    def test_validator_maps_short_ids_without_any_visual_citation(self):
        value=validate_light_answer(answer('FAIL',['m1'],['m2']),request())
        self.assertEqual([m['verdict'] for m in value['member_results']],['FAIL','UNRESOLVED'])
        self.assertEqual([m['candidate_id'] for m in value['member_results']],['node1','node2'])
        self.assertEqual(value['sample_reviews'],[])
        self.assertEqual(value['verdict'],'FAIL')
        self.assertTrue(value['independent_unresolved'])

    def test_other_members_follow_summary_even_for_fail(self):
        value=validate_light_answer(answer('FAIL',['m1']),request())
        self.assertEqual([m['verdict'] for m in value['member_results']],['FAIL','FAIL'])

    def test_invalid_fields_fail_locally(self):
        for change in ({'verdict':'MAYBE'},{'verdict':[]},{'reason':' '},
                       {'failed_members':['unknown']},{'unresolved_members':'m1'}):
            with self.subTest(change=change),self.assertRaises(ValueError):
                validate_light_answer({**answer(),**change},request())

    def test_fail_member_cannot_be_hidden_by_pass_summary(self):
        result=validate_light_answer(answer('PASS',['m1']),request())
        self.assertEqual(result['verdict'],'FAIL')

    def test_merge_keeps_unresolved_without_legacy_sample_reviews(self):
        envelope=request(); parts=[copy.deepcopy(envelope),copy.deepcopy(envelope)]
        results=[validate_light_answer(answer('FAIL',['m1']),parts[0]),unresolved('R.C1','missing screenshot')]
        result=merge_answers(envelope,parts,results)
        self.assertEqual(result['verdict'],'FAIL')
        self.assertEqual(result['sample_reviews'],[])
        self.assertTrue(result['independent_unresolved'])

    def test_light_pass_survives_aggregate_without_citations(self):
        rows=[judged_row(verdict='PASS')]
        result=aggregate(compiled(('R.C1',)),rows,[],PUBLICATION,scoring_policy=POLICY)
        self.assertEqual(result['formal_score'],10)
        self.assertEqual(result['requirements'][0]['conditions'][0]['judge_result']['judge_protocol'],PROTOCOL)

    def test_missing_local_evidence_stays_unresolved_in_aggregate(self):
        row=judged_row(verdict='PASS')
        result=unresolved('R.C1','missing required state');result['judge_protocol']=PROTOCOL
        row=apply_judge(row,result)
        scored=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        self.assertIsNone(scored['formal_score'])
        self.assertEqual(scored['requirements'][0]['conditions'][0]['verdict'],'UNRESOLVED')

    def test_legacy_and_program_leaves_still_require_evidence(self):
        row=judged_row(verdict='PASS')
        row['judge_result'].pop('judge_protocol')
        result=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        self.assertIsNone(result['formal_score'])
        self.assertEqual(result['requirements'][0]['conditions'][0]['verdict'],'UNRESOLVED')

    def test_aggregate_to_severity_batches_requirement_and_preserves_each_grade(self):
        source=compiled();rows=[judged_row('R.C1'),judged_row('R.C2')]
        first=aggregate(source,rows,[],PUBLICATION,scoring_policy=POLICY)
        failed=[c for r in first['requirements'] for c in r['conditions'] if c['verdict']=='FAIL']
        calls=[]
        def call(prompt,images):
            calls.append(prompt);data=json.loads(prompt.split('FAILURE_DATA\n',1)[1])
            self.assertEqual(images,[]);self.assertEqual(data['requirement_id'],'R')
            answers={}
            for item in data['evidence']:
                eid=item['evidence_id']; deduction=.5 if eid=='R.C1' else 1.5
                self.assertIn('Concrete observed result.',item['allowed_evidence_refs'])
                self.assertIn(eid,item['allowed_evidence_refs'])
                answers[eid]={'evidence_id':eid,'status':'SCORED','deduction':deduction,
                    'level':'light' if deduction==.5 else 'severe','reason':'Concrete impact.', 'evidence_refs':[eid]}
            return {'model':'fake','finish_reason':'stop','content':json.dumps({'answers':answers})}
        with tempfile.TemporaryDirectory() as tmp:
            bundle=grade(source,failed,None,None,{'judge_protocol':PROTOCOL,'model':'fake','max_attempts':2},Path(tmp)/'severity',call=call)
        self.assertEqual(len(calls),1);self.assertEqual(bundle['api_calls'],1)
        self.assertEqual([r['deduction'] for r in bundle['results']],[.5,1.5])
        final=aggregate(source,rows,[],PUBLICATION,severities={r['evidence_id']:r for r in bundle['results']},scoring_policy=POLICY)
        self.assertEqual(final['formal_score'],8)

    def test_light_severity_missing_task_retries_only_missing_without_feedback(self):
        rows=[judged_row('R.C1'),judged_row('R.C2')];calls=[]
        contexts={eid:{'requirement_id':'R','source_condition':'Exact condition'} for eid in ('R.C1','R.C2')}
        def call(prompt,images):
            data=json.loads(prompt.split('FAILURE_DATA\n',1)[1]);calls.append(data)
            item=data['evidence'][-1];eid=item['evidence_id']
            value={'evidence_id':eid,'status':'SCORED','deduction':.5,'level':'light','reason':'Impact.', 'evidence_refs':[eid]}
            return {'model':'fake','finish_reason':'stop','content':json.dumps({'answers':{eid:value}})}
        with tempfile.TemporaryDirectory() as tmp:
            bundle=grade_failed_evidence(rows,contexts,None,None,{'judge_protocol':PROTOCOL,'model':'fake'},Path(tmp)/'severity',call=call)
        self.assertEqual([len(c['evidence']) for c in calls],[2,1])
        self.assertEqual(calls[1]['evidence'][0]['evidence_id'],'R.C1')
        self.assertNotIn('validation_feedback',json.dumps(calls))
        self.assertEqual(bundle['status'],'COMPLETE')

    def test_invalid_severity_is_not_retried_or_imputed(self):
        row=judged_row();context={'R.C1':{'requirement_id':'R','source_condition':'Exact'}}
        calls=[]
        def call(*_):
            calls.append(1)
            return {'model':'fake','finish_reason':'stop','content':json.dumps({'answers':{'R.C1':{
                'evidence_id':'R.C1','status':'SCORED','deduction':2,'level':'medium','reason':'Impact.','evidence_refs':['R.C1']}}})}
        with tempfile.TemporaryDirectory() as tmp:
            result=grade_failed_evidence([row],context,None,None,{'judge_protocol':PROTOCOL,'model':'fake','max_attempts':3},Path(tmp)/'severity',call=call)
        self.assertEqual(len(calls),1);self.assertIsNone(result['results'][0]['deduction'])

    def test_build_request_selects_light_refs(self):
        result=build_request(judged_row(),{'requirement_id':'R','source_condition':'Exact'})
        self.assertIn('R.C1',result['allowed_evidence_refs'])
        self.assertNotIn('sample:',json.dumps(result))

    def test_release_identity_records_model_protocol_prompt_and_batch_table(self):
        with patch('scripts.eval_rules_generation.runtime.release.read',return_value={'judge_protocol':PROTOCOL,'model':'fake'}), \
             patch('scripts.eval_rules_generation.runtime.light_batching.load_plan',return_value={'frozen':'table'}):
            value=light_judge_identity(Path('unused'))
        self.assertEqual(value['judge_model'],'fake');self.assertEqual(value['judge_protocol'],PROTOCOL)
        self.assertEqual(len(value['prompt_sha256']),64);self.assertEqual(len(value['batch_plan_sha256']),64)

    def test_release_identity_validates_embedded_plan_with_limits_only_in_plan(self):
        from scripts.eval_rules_generation.runtime.light_batching import build_plan
        plan=build_plan([{'evidence_id':'R.C1'}],{'case_id':'test','groups':[
            {'group_id':'G1','evidence_ids':['R.C1'],'basis':{'capture_family':'same_region_initial_static'}}]},
            limits={'batch_max_tasks':7})
        config={'transport_protocol':PROTOCOL,'model':'fake','light_batch_plan':plan}
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp);path=directory/'judge_config.json'
            path.write_text(json.dumps(config),encoding='utf8')
            self.assertEqual(light_judge_identity(directory)['judge_protocol'],PROTOCOL)
            config['light_batch_plan']['limits']['batch_max_tasks']=8
            path.write_text(json.dumps(config),encoding='utf8')
            with self.assertRaisesRegex(ValueError,'changed after freezing'):
                light_judge_identity(directory)


if __name__=='__main__':unittest.main()
