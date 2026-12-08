import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts.eval_rules_generation.runtime.experiment.multi_judge import make_request,validate_answer,apply_result,answer_template,call_judge

def fixture():
    condition={'evidence_id':'R.C1','required_states':['before','after']}
    samples=[{'sample_id':'s'+str(i),'state_templates':[state],'asset_ids':['a'+str(i),'crop'+str(i)],
              'snapshot':{'targets':{'group':[{'candidate_id':'n1','computed_style':{'color':'red'},'text_raw':'A. B.'}]}}}
             for i,state in enumerate(condition['required_states'])]
    assets=[{'asset_id':'a'+str(i),'sample_id':'s'+str(i),'kind':'viewport','path':'same.png'} for i in range(2)]
    assets +=[{'asset_id':'crop'+str(i),'sample_id':'s'+str(i),'kind':'target_context','path':'crop.png'} for i in range(2)]
    envelope={'evidence_id':'R.C1','criterion':{'source_condition':'One complete condition; preserve both states.'},'source_fields':{},
       'resolution':{'group':{'members':[{'candidate_id':'n1'}]}},'samples':samples,'assets':assets,
       'known_sampling_limits':[{'reason':'finite observation'}]}
    request,images=make_request(envelope,condition,samples)
    answer={'evidence_id':'R.C1','verdict':'PASS','reason':'Synthetic test only',
      'coverage':[{'unit_id':u['unit_id'],'sufficient':True,'reason':'TEST','evidence_refs':[u['allowed_evidence_refs'][0]]} for u in request['target_state_units']],
      'findings':[{'kind':'observation','reason':'TEST','evidence_refs':['sample:s0']}],'independent_unresolved':[]}
    return request,answer,images

class MultiJudgeTests(unittest.TestCase):
    def test_template_contains_every_unit_without_prefilling_a_judgment(self):
        request,_,_=fixture();template=answer_template(request)
        self.assertEqual([r['unit_id'] for r in template['coverage']],[u['unit_id'] for u in request['target_state_units']])
        self.assertIsNone(template['verdict'])
        self.assertTrue(all(r['sufficient'] is None and r['evidence_refs']==[] for r in template['coverage']))
    def test_all_frames_source_and_sampling_limits_survive_compaction(self):
        q,a,images=fixture();self.assertEqual(len(images),2)
        self.assertEqual(q['samples'][0]['snapshot']['targets']['group'][0]['text_raw'],'A. B.')
        self.assertEqual(len(q['shared_facts']),1);self.assertEqual(q['known_sampling_limits'],[{'reason':'finite observation'}])
        self.assertEqual(validate_answer(a,q)['verdict'],'PASS')
    def test_missing_state_foreign_ref_or_false_sufficiency_never_pass(self):
        q,a,_=fixture()
        for kind in ['missing','foreign','gap']:
            x=copy.deepcopy(a)
            if kind=='missing':x['coverage'].pop()
            if kind=='foreign':x['coverage'][0]['evidence_refs']=['sample:invented']
            if kind=='gap':x['coverage'][0]['sufficient']=False
            with self.subTest(kind=kind),self.assertRaises(ValueError):validate_answer(x,q)
    def test_fail_needs_actual_cited_violation_and_preserves_gap(self):
        q,a,_=fixture();a['verdict']='FAIL'
        with self.assertRaises(ValueError):validate_answer(a,q)
        a['findings'][0]['kind']='violation';a['coverage'][1]['sufficient']=False
        x=validate_answer(a,q);self.assertEqual(x['verdict'],'FAIL');self.assertTrue(x['independent_unresolved'])
    def test_direct_failure_survives_api_pass(self):
        q,a,_=fixture();row={'atoms':[{'atom_id':'A1','verdict':'FAIL','evidence_refs':['sample:s0']}],'judge_mode':'mandatory'}
        self.assertEqual(apply_result(row,validate_answer(a,q))['verdict'],'FAIL')

    def test_byte_identical_attachments_keep_each_state_asset_and_fact(self):
        samples=[{'sample_id':f's{i}','state_templates':[f't{i}'],'asset_ids':[f'a{i}'],
                  'snapshot':{'targets':{'x':[{'candidate_id':'n','text_raw':str(i)}]}}} for i in range(3)]
        assets=[{'asset_id':f'a{i}','sample_id':f's{i}','kind':'viewport','path':f'{i}.png',
                 'sha256':('a' if i<2 else 'b')*64} for i in range(3)]
        condition={'required_states':['t0','t1','t2']}
        env={'evidence_id':'R.C1','criterion':{},'source_fields':{},'resolution':{'x':{'members':[]}},'assets':assets}
        request,images=make_request(env,condition,samples)
        self.assertEqual(len(images),2);self.assertEqual(len(request['assets']),3)
        self.assertEqual([a['path'] for a in request['assets']],['attached-image:1','attached-image:1','attached-image:2'])
        self.assertEqual([s['asset_ids'] for s in request['samples']],[['a0'],['a1'],['a2']])
        self.assertEqual([s['snapshot']['targets']['x'][0]['text_raw'] for s in request['samples']],['0','1','2'])
        self.assertTrue({'asset:a0','asset:a1','asset:a2'}<=set(request['allowed_evidence_refs']))

    def test_credit_pressure_wait_does_not_burn_the_semantic_attempt_budget(self):
        q,a,_=fixture();q['assets']=[]
        class Pressure(Exception):status_code=402
        calls=[]
        def client(*args):
            calls.append(True)
            if len(calls)==1:raise Pressure()
            return {'model':'m','content':json.dumps(a),'finish_reason':'stop'}
        config={'model':'m','max_attempts':1,'max_request_characters':240000,'max_images':24}
        with tempfile.TemporaryDirectory() as name,patch('scripts.eval_rules_generation.runtime.experiment.multi_judge.time.sleep') as sleep:
            result=call_judge(q,[],Path(name),Path(name)/'call',config,client)
            self.assertEqual(result['verdict'],'PASS');self.assertEqual(len(calls),2)
            sleep.assert_called_once_with(60)

if __name__=='__main__':unittest.main()
