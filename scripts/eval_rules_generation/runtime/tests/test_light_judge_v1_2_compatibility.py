"""Page element identities keep 1.1 attribution and single-Evidence severity."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.eval_rules_generation.runtime.api_judge import apply_judge, validate_light_answer_v1_2
from scripts.eval_rules_generation.runtime.judge_partitions import merge_answers
from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
from scripts.eval_rules_generation.runtime.severity import grade, source_contexts
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_1 as severity
from scripts.eval_rules_generation.runtime.tests.test_light_judge_compatibility import compiled, answer
from scripts.eval_rules_generation.runtime.tests.test_light_judge_v1_1_compatibility import request as old_request
from scripts.eval_rules_generation.runtime.tests.test_severity_scoring import POLICY, PUBLICATION

PROTOCOL='light-judge/1.2'


def request(eid='R.C1'):
    q=old_request(eid);q['judge_protocol']=PROTOCOL
    for member in q['members']:member['member_id']=member['candidate_id']
    return q


def judged(eid='R.C1',failed=None,unknown=None):
    rid,cid=eid.split('.')
    row={'evidence_id':eid,'requirement_id':rid,'condition_id':cid,'mandatory':True,
         'judge_required':True,'judge_mode':'mandatory','atoms':[],'unresolved_atoms':[]}
    q=request(eid)
    value=validate_light_answer_v1_2(answer('FAIL',failed,unknown),q)
    return apply_judge(row,merge_answers(q,[q],[value]))


class LightV12CompatibilityTests(unittest.TestCase):
    def test_short_ids_keep_three_failures_and_other_members_pass(self):
        row=judged(failed=['node1','node4','node6'])
        states=[r['verdict'] for r in row['judge_result']['member_results']]
        self.assertEqual(states,['FAIL','PASS','PASS','FAIL','PASS','FAIL','PASS','PASS'])
        value=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        condition=value['requirements'][0]['conditions'][0]
        data=severity.build_request(condition,source_contexts(compiled())['R.C1'],protocol=PROTOCOL)
        self.assertEqual(data['failed_members'],['node1','node4','node6'])
        self.assertEqual([f['member_id'] for f in data['failure_facts']],['node1','node4','node6'])
        self.assertNotIn('R.C1.node',json.dumps(data))

    def test_same_element_two_logical_targets_has_one_failure_id(self):
        q=request();q['members']=[q['members'][0],{**q['members'][0],'target':'alias'}]
        result=validate_light_answer_v1_2(answer('FAIL',['node1']),q)
        merged=merge_answers(q,[q],[result])
        self.assertEqual(merged['failed_members'],['node1'])
        self.assertEqual(len(merged['member_results']),2)

    def test_unspecified_failure_and_independent_unknown_block_publication(self):
        row=judged(unknown=['node2'])
        value=aggregate(compiled(('R.C1',)),[row],[],PUBLICATION,scoring_policy=POLICY)
        c=value['requirements'][0]['conditions'][0]
        self.assertEqual(c['verdict'],'FAIL');self.assertTrue(c['unresolved_details'])
        self.assertIsNone(value['formal_score'])
        request_data=severity.build_request(c,source_contexts(compiled())['R.C1'],protocol=PROTOCOL)
        self.assertEqual(request_data['failed_members'],[])
        self.assertTrue(request_data['failure_members_unspecified'])

    def test_two_tasks_sharing_element_still_receive_separate_severity_calls(self):
        rows=[judged(eid,failed=['node1']) for eid in ('R.C1','R.C2')]
        calls=[]
        def call(prompt,images):
            data=json.loads(prompt.split('FAILURE_DATA\n',1)[1]);calls.append(data)
            self.assertEqual(data['judge_protocol'],PROTOCOL)
            self.assertEqual(len(data['evidence']),1)
            self.assertEqual(data['evidence'][0]['failed_members'],['node1'])
            eid=data['evidence'][0]['evidence_id']
            return {'model':'fake','content':json.dumps({'answers':{eid:{'evidence_id':eid,
                'status':'SCORED','level':'light','deduction':.5,'reason':'Local impact.',
                'evidence_refs':[eid]}}})}
        with tempfile.TemporaryDirectory() as folder:
            result=grade(compiled(),rows,None,None,{'judge_protocol':PROTOCOL,'model':'fake'},Path(folder)/'s',call=call)
        self.assertEqual(result['api_calls'],2)
        self.assertEqual(result['judge_protocol'],PROTOCOL)
        self.assertEqual(result['prompt_sha256'],severity.PROMPT_SHA256_V1_2)

    def test_font_special_case_stays_in_its_facts_not_every_prompt(self):
        source=compiled(('R.C1',))
        source['requirements'][0]['conditions'][0]['assertions']=[{'id':'A1',
            'predicate':'font_stack_prefix','property':'computed_font_family_stack',
            'expected':['Arial','Helvetica','sans-serif']}]
        row={'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','atoms':[{
            'atom_id':'A1','verdict':'FAIL','predicate':'font_stack_prefix',
            'property':'computed_font_family_stack','reason':'Incomplete font stack.', 'observed':['Arial']}]}
        before=copy.deepcopy(row)
        data=severity.build_request(row,source_contexts(source)['R.C1'],protocol=PROTOCOL)
        self.assertEqual(data['failure_facts'][0]['expected'],['Arial','Helvetica','sans-serif'])
        self.assertIn('完整的计算字体栈',data['failure_facts'][0]['observed_meaning'])
        self.assertNotIn('计算字体栈',severity.protocol_prompt(PROTOCOL)[0])
        self.assertIn('计算字体栈',severity.protocol_prompt('light-judge/1.1')[0])
        self.assertEqual(row,before)

    def test_release_binds_batch_plan_and_measurement_plan(self):
        from scripts.eval_rules_generation.runtime.release import light_judge_identity
        from scripts.eval_rules_generation.runtime.common import fingerprint
        from scripts.eval_rules_generation.runtime.light_judge_v1_2 import build_measurement_plan
        cfg={'judge_protocol':PROTOCOL,'model':'fake','light_measurement_plan':build_measurement_plan({
            'conditions':[{'evidence_id':'R.C1','source_check':'底色为 #cccccc'}]})}
        with patch('scripts.eval_rules_generation.runtime.release.read',return_value=cfg), \
             patch('scripts.eval_rules_generation.runtime.light_batching.load_plan',return_value={'protocol':PROTOCOL}):
            identity=light_judge_identity(Path('fixture'))
        self.assertEqual(identity['measurement_plan_sha256'],fingerprint(cfg['light_measurement_plan']))
        self.assertEqual(identity['judge_protocol'],PROTOCOL)

    def test_release_rejects_unreviewed_measurement_gap(self):
        from scripts.eval_rules_generation.runtime.release import light_judge_identity
        from scripts.eval_rules_generation.runtime.light_judge_v1_2 import build_measurement_plan
        cfg={'judge_protocol':PROTOCOL,'model':'fake','light_measurement_plan':build_measurement_plan({
            'conditions':[{'evidence_id':'R.C1','source_check':'包含3个选项'}]})}
        with patch('scripts.eval_rules_generation.runtime.release.read',return_value=cfg), \
             patch('scripts.eval_rules_generation.runtime.light_batching.load_plan',return_value={'protocol':PROTOCOL}):
            with self.assertRaisesRegex(ValueError,'reviewed'):light_judge_identity(Path('fixture'))


if __name__=='__main__':unittest.main()
