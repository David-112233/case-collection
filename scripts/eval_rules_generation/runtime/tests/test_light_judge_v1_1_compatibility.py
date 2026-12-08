"""1.1 member attribution and isolated severity without changing DEC-038."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.api_judge import validate_light_answer, validate_light_answer_v1_1, apply_judge, unresolved
from scripts.eval_rules_generation.runtime.judge_partitions import merge_answers
from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
from scripts.eval_rules_generation.runtime.severity import grade, source_contexts
from scripts.eval_rules_generation.runtime.experiment.light_severity_v1_1 import build_request, build_prompt
from scripts.eval_rules_generation.runtime.release import light_judge_identity
from scripts.eval_rules_generation.runtime.tests.test_light_judge_compatibility import compiled, answer
from scripts.eval_rules_generation.runtime.tests.test_severity_scoring import POLICY, PUBLICATION

PROTOCOL='light-judge/1.1'


def request(eid='R.C1'):
    return {'evidence_id':eid,'judge_protocol':PROTOCOL,'criterion':{'source_condition':'Frozen exact condition'},
            'members':[{'member_id':eid+'.m'+str(i),'candidate_id':'node'+str(i),'target':'items'} for i in range(1,9)]}


def judged_row(eid='R.C1', verdict='FAIL', failed=None, unknown=None):
    rid,cid=eid.split('.')
    row={'evidence_id':eid,'requirement_id':rid,'condition_id':cid,'mandatory':True,
         'judge_required':True,'judge_mode':'mandatory','atoms':[],'unresolved_atoms':[]}
    result=validate_light_answer_v1_1(answer(verdict,failed,unknown),request(eid))
    return apply_judge(row,result)


class LightV11CompatibilityTests(unittest.TestCase):
    def test_only_three_of_eight_listed_members_fail(self):
        failed=['R.C1.m1','R.C1.m3','R.C1.m8']
        value=validate_light_answer_v1_1(answer('FAIL',failed,['R.C1.m2']),request())
        self.assertEqual([m['verdict'] for m in value['member_results']],
                         ['FAIL','UNRESOLVED','FAIL','PASS','PASS','PASS','PASS','FAIL'])
        self.assertEqual(value['failed_members'],failed)
        self.assertEqual(value['judge_protocol'],PROTOCOL)

    def test_unspecified_failure_remains_evidence_fail_without_member_invention(self):
        value=validate_light_answer_v1_1(answer('FAIL'),request())
        self.assertEqual(value['member_results'],[])
        self.assertEqual(value['verdict'],'FAIL')
        merged=merge_answers(request(),[request()],[value])
        row=apply_judge(judged_row(),merged)
        scored=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        condition=scored['requirements'][0]['conditions'][0]
        self.assertEqual(condition['verdict'],'FAIL')
        data=build_request(condition,source_contexts(compiled(('R.C1',)))['R.C1'])
        self.assertEqual(data['failed_members'],[])
        self.assertTrue(data['failure_members_unspecified'])
        self.assertIn('未列出具体成员',data['failed_members_note'])

    def test_unspecified_fail_with_explicit_unknown_survives_aggregation(self):
        value=validate_light_answer_v1_1(answer('FAIL',unknown=['R.C1.m2']),request())
        merged=merge_answers(request(),[request()],[value])
        row=apply_judge(judged_row(),merged)
        scored=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        condition=scored['requirements'][0]['conditions'][0]
        self.assertEqual(condition['verdict'],'FAIL')
        self.assertTrue(condition['unresolved_details'])
        self.assertIsNone(scored['formal_score'])

    def test_fail_and_independent_unknown_of_same_member_not_lost_in_merge(self):
        value=validate_light_answer_v1_1(answer('FAIL',['R.C1.m1'],['R.C1.m1']),request())
        merged=merge_answers(request(),[request()],[value])
        self.assertEqual(merged['failed_members'],['R.C1.m1'])
        self.assertEqual(merged['unresolved_members'],['R.C1.m1'])
        self.assertTrue(merged['independent_unresolved'])

    def test_failed_and_missing_shards_preserve_uncertainty(self):
        part1=request();part1['members']=part1['members'][:4]
        part2=request();part2['members']=part2['members'][4:]
        first=validate_light_answer_v1_1(answer('FAIL',['R.C1.m1']),part1)
        result=merge_answers(request(),[part1,part2],[first,unresolved('R.C1','missing state')])
        self.assertEqual(result['verdict'],'FAIL')
        self.assertEqual(result['failed_members'],['R.C1.m1'])
        self.assertEqual(len(result['unresolved_members']),4)
        self.assertEqual(len(result['member_results']),8)

    def test_pass_survives_without_citations_but_protocol_mismatch_does_not(self):
        row=judged_row(verdict='PASS')
        self.assertEqual(aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)['formal_score'],10)
        row['judge_result']['judge_protocol']='light-judge/1.0'
        self.assertIsNone(aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)['formal_score'])

    def test_severity_has_only_explicit_failed_members_in_one_namespace(self):
        failed=['R.C1.m1','R.C1.m3','R.C1.m8']
        data=build_request(judged_row(failed=failed),source_contexts(compiled())['R.C1'])
        self.assertEqual(data['failed_members'],failed)
        self.assertEqual(len(data['failure_facts']),3)
        self.assertTrue(all('candidate_id' not in f for f in data['failure_facts']))
        self.assertEqual(data['requirement_description'],'Frozen requirement')

    def test_font_failure_carries_full_stack_semantics_and_frozen_expected(self):
        source=compiled(('R.C1',))
        assertion={'id':'A1','predicate':'font_stack_prefix','property':'computed_font_family_stack',
                   'expected':['Arial','Helvetica','sans-serif'],'expected_kind':'exact','tolerance':None}
        source['requirements'][0]['conditions'][0]['assertions']=[assertion]
        row={'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','atoms':[
            {'atom_id':'A1','predicate':'font_stack_prefix','property':'computed_font_family_stack','verdict':'FAIL',
             'members':[{'candidate_id':'node1','verdict':'FAIL','reason':'Captured stack differs.',
                         'observed':['Arial'],'evidence_refs':['sample:s1']}]}]}
        before=copy.deepcopy(row)
        data=build_request(row,source_contexts(source)['R.C1'])
        fact=data['failure_facts'][0]
        self.assertEqual(fact['observed'],['Arial'])
        self.assertEqual(fact['expected'],assertion['expected'])
        self.assertEqual(fact['expected_source'],'frozen_assertions.A1')
        self.assertIn('完整的计算字体栈',fact['observed_meaning'])
        self.assertEqual(data['failed_members'],['node1'])
        self.assertEqual(row,before)

    def test_historical_merged_failures_use_leaf_declared_members_only_for_offline_projection(self):
        old_request=request();old_request['judge_protocol']='light-judge/1.0'
        for index,member in enumerate(old_request['members'],1):member['member_id']='m'+str(index)
        leaf=validate_light_answer(answer('FAIL',['m1','m4','m6']),old_request)
        old_result=merge_answers(old_request,[old_request],[leaf])
        self.assertEqual(len(old_result['failed_members']),8)
        row=apply_judge(judged_row(),old_result);before=copy.deepcopy(row)
        data=build_request(row,source_contexts(compiled())['R.C1'])
        self.assertEqual(data['failed_members'],['R.C1.m1','R.C1.m4','R.C1.m6'])
        self.assertEqual(len(data['failure_facts']),3)
        self.assertEqual(row,before)

    def test_unknown_expected_is_not_invented_from_condition_text(self):
        row={'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','atoms':[
            {'atom_id':'A1','predicate':'font_stack_prefix','verdict':'FAIL','reason':'Mismatch.',
             'property':'computed_font_family_stack','observed':['Arial']} ]}
        data=build_request(row,{'requirement_id':'R','source_condition':'Arial Helvetica sans-serif'})
        self.assertNotIn('expected',data['failure_facts'][0])

    def test_each_fail_in_same_requirement_has_independent_request_and_grade(self):
        rows=[judged_row(eid,failed=[eid+'.m1']) for eid in ('R.C1','R.C2')];calls=[]
        def call(prompt,images):
            data=json.loads(prompt.split('FAILURE_DATA\n',1)[1]);calls.append(data)
            self.assertEqual(images,[]);self.assertEqual(len(data['evidence']),1)
            item=data['evidence'][0];eid=item['evidence_id'];light=eid=='R.C1'
            result={'evidence_id':eid,'status':'SCORED','deduction':.5 if light else 1.5,
                    'level':'light' if light else 'severe','reason':'Concrete impact.','evidence_refs':[eid]}
            return {'model':'fake','finish_reason':'stop','content':json.dumps({'answers':{eid:result}})}
        with tempfile.TemporaryDirectory() as tmp:
            bundle=grade(compiled(),rows,None,None,{'judge_protocol':PROTOCOL,'model':'fake'},Path(tmp)/'severity',call=call)
        self.assertEqual(len(calls),2);self.assertEqual(bundle['api_calls'],2)
        self.assertEqual([r['deduction'] for r in bundle['results']],[.5,1.5])
        final=aggregate(compiled(),rows,[],PUBLICATION,scoring_policy=POLICY,
                        severities={r['evidence_id']:r for r in bundle['results']})
        self.assertEqual(final['formal_score'],8)

    def test_invalid_severity_never_imputes_or_retries_semantic_answer(self):
        calls=[]
        def call(prompt,images):
            calls.append(prompt)
            return {'model':'fake','content':json.dumps({'answers':{'R.C1':{'evidence_id':'R.C1','status':'SCORED',
                    'deduction':2,'level':'medium','reason':'Impact.','evidence_refs':['R.C1']}}})}
        with tempfile.TemporaryDirectory() as tmp:
            bundle=grade(compiled(('R.C1',)),[judged_row(failed=['R.C1.m1'])],None,None,
                         {'judge_protocol':PROTOCOL,'model':'fake','max_attempts':3},Path(tmp)/'severity',call=call)
        self.assertEqual(len(calls),1)
        self.assertEqual(bundle['results'][0]['status'],'UNRESOLVED')
        self.assertIsNone(bundle['results'][0]['deduction'])

    def test_release_identity_binds_v11_prompt(self):
        from scripts.eval_rules_generation.runtime.light_judge_v1_1 import PROMPT_SHA256
        with patch('scripts.eval_rules_generation.runtime.release.read',return_value={'judge_protocol':PROTOCOL,'model':'fake'}), \
             patch('scripts.eval_rules_generation.runtime.light_batching.load_plan',return_value={'frozen':'v1.1'}):
            identity=light_judge_identity(Path('unused'))
        self.assertEqual(identity['judge_protocol'],PROTOCOL)
        self.assertEqual(identity['prompt_sha256'],PROMPT_SHA256)


if __name__=='__main__':unittest.main()
