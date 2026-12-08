"""Synthetic-only reference and direct-fact attribution checks."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from scripts.eval_rules_generation.runtime.experiment.case_gates import make_request,validate_answer,judge_case_gates,pack_inventory,unpack_inventory
from scripts.eval_rules_generation.runtime.experiment.tests.test_severity_report import row


class CaseGateTests(unittest.TestCase):
    def setUp(self):
        self.compiled={'requirements':[{'id':'S','conditions':[{'id':'C1','source_check':'The synthetic item is required.'}]}],
            'quality_gate':[{'id':'G1','class':'fatal','check':'DOM'},
                {'id':'G5-1','class':'ordinary','check':'The synthetic item must not be replaced.', 'overlap_with':['S'],'attribution':'Only the same direct fact is counted once.'}]}
        self.rows=[row()]
        self.packet={'subject':{'output_sha256':'1'*64},'samples':[{'sample_id':'s0','state_templates':['synthetic_state']}],
            'assets':[],'environment_check':{'status':'PASS'},'resolution':{'inventory':{'candidates':[{'candidate_id':'n1','tag':'div'}],'truncated':False,'limitations':[]}}}
        self.gates=[{'gate_id':'G1','verdict':'PASS','facts':[],'fatal':True},
                    {'gate_id':'G5-1','verdict':'UNRESOLVED','facts':[],'unresolved':['Old unsupported route.'] }]
        self.request,self.images,self.paths=make_request(self.compiled,self.rows,self.compiled['quality_gate'][1],self.packet)

    def answer(self,**extra):
        value={'gate_id':'G5-1','verdict':'FAIL','reason':'Confirmed synthetic forbidden replacement.',
            'evidence_refs':['sample:s0'],'basis_kind':'evidence','evidence_sufficient':True,
            'findings':[{'reason':'The actual replacement is the same recorded direct synthetic displacement.',
                'evidence_refs':['sample:s0'],'same_fact_failure_id':'failure-1','same_fact_reason':'Same recorded object and direct replacement observation.'}],
            'independent_unresolved':[]}
        value.update(extra);return value

    def test_overlap_declaration_does_not_create_attribution_without_api_same_fact(self):
        answer=self.answer();answer['findings'][0].update(same_fact_failure_id=None,same_fact_reason=None)
        result=self.run_gate(answer)
        self.assertEqual(result['attribution_audit'],[])
        self.assertNotIn('fact_ids',result['condition_rows'][0]['atoms'][0])
        self.assertEqual(result['gates'][1]['verdict'],'FAIL')

    def test_exact_direct_failure_binding_supplies_shared_fact_id_without_rewriting_verdict(self):
        result=self.run_gate(self.answer())
        fact=result['gates'][1]['facts'][0]['fact_id']
        self.assertIn(fact,result['condition_rows'][0]['atoms'][0]['fact_ids'])
        self.assertEqual(result['condition_rows'][0]['verdict'],'FAIL')
        self.assertNotIn('fact_ids',self.rows[0]['atoms'][0])
        self.assertEqual(result['gates'][0],self.gates[0])

    def test_invented_reference_and_overlap_id_cannot_fake_same_fact(self):
        answer=self.answer();answer['findings'][0]['evidence_refs']=['sample:invented']
        with self.assertRaises(ValueError):validate_answer(answer,self.request)
        answer=self.answer();answer['findings'][0]['same_fact_failure_id']='S'
        with self.assertRaises(ValueError):validate_answer(answer,self.request)
        answer=self.answer();answer['findings'][0]['evidence_refs']=['inventory:n1']
        with self.assertRaises(ValueError):validate_answer(answer,self.request)

    def test_causal_failure_is_not_available_for_direct_gate_dedup(self):
        self.rows[0]['atoms'][0]['model_dependency_failure']={'confirmed':True}
        request,_,_=make_request(self.compiled,self.rows,self.compiled['quality_gate'][1],self.packet)
        self.assertEqual(request['failure_catalog'],[])
        with self.assertRaises(ValueError):validate_answer(self.answer(),request)

    def test_global_pass_requires_complete_inventory_and_citation(self):
        answer=self.answer(verdict='PASS',findings=[],basis_kind='global_inventory',evidence_refs=['inventory:whole_dom'])
        self.assertEqual(validate_answer(answer,self.request)['verdict'],'PASS')
        self.request['program_inventory']=unpack_inventory(self.request['program_inventory'])
        self.request['program_inventory']['truncated']=True
        with self.assertRaises(ValueError):validate_answer(answer,self.request)

    def test_independent_unknown_survives_confirmed_gate_fail(self):
        answer=self.answer(independent_unresolved=[{'reason':'Separate synthetic phase was not observed.'}])
        result=self.run_gate(answer)
        self.assertEqual(result['gates'][1]['verdict'],'FAIL');self.assertTrue(result['gates'][1]['unresolved'])
        answer['verdict']='PASS';answer['findings']=[]
        with self.assertRaises(ValueError):validate_answer(answer,self.request)

    def test_empty_packet_cannot_generate_inferred_pass_or_api_call(self):
        packet={**self.packet,'resolution':{},'samples':[]}
        rows=[row(verdict='UNRESOLVED')]
        with tempfile.TemporaryDirectory() as tmp:
            result=judge_case_gates(self.compiled,rows,self.gates,packet,Path(tmp),{'model':'synthetic-api','max_attempts':4},Path(tmp)/'gate',
                call=lambda *args:self.fail('No factual references means no API call.'))
        self.assertEqual(result['gates'][1]['verdict'],'UNRESOLVED');self.assertEqual(result['api_calls'],0)

    def test_large_repeated_inventory_is_exactly_reversible_without_member_sampling(self):
        candidates=[{'candidate_id':'node-'+str(i),'selector':'body > main > div > label:nth-child('+str(i+1)+')',
            'tag':'label','attributes':{},'box':{'x':i%75*5,'y':i//75*5,'width':5,'height':5},'text':''} for i in range(3750)]
        raw={'candidates':candidates,'truncated':False,'limitations':['DOM is not proof of interaction.']}
        packed=pack_inventory(raw)
        self.assertEqual(unpack_inventory(packed),raw)
        self.assertEqual(packed['record_count'],3750)
        self.assertLess(len(json.dumps(packed)),len(json.dumps(raw))//3)

    def test_mixed_missing_inventory_fields_do_not_become_null_properties(self):
        raw={'candidates':[{'candidate_id':'a','text':None},{'candidate_id':'b'}]}
        self.assertEqual(unpack_inventory(pack_inventory(raw)),raw)

    def test_boolean_integer_float_and_null_remain_distinct(self):
        raw={'candidates':[{'candidate_id':str(i),'value':v} for i,v in enumerate([True,1,1.0,False,0,0.0,None])]*20}
        recovered=unpack_inventory(pack_inventory(raw))
        self.assertEqual(json.dumps(recovered,sort_keys=True),json.dumps(raw,sort_keys=True))

    def test_cited_erase_states_use_all_original_viewports_and_no_group_crop_sampling(self):
        packet=copy.deepcopy(self.packet)
        packet['samples']=[{'sample_id':sid,'state_templates':[state],'action_log':[{'action':state}]} for sid,state in
            [('s0','static_initial_no_hover_no_focus'),('s14','accumulated'),('s15','erase_held'),('s16','erase_released'),('unrelated','other')]]
        packet['assets']=[{'asset_id':'view-'+s['sample_id'],'sample_id':s['sample_id'],'kind':'viewport','sha256':'1'*64} for s in packet['samples']]
        packet['assets'] += [{'asset_id':'crop'+str(i),'sample_id':'s15','kind':'target_context'} for i in range(3750)]
        rows=copy.deepcopy(self.rows);rows[0]['atoms'][0]['evidence_refs']=['sample:s14','asset:view-s15','sample:s16']
        request,images,_=make_request(self.compiled,rows,self.compiled['quality_gate'][1],packet)
        self.assertEqual([a['sample_id'] for a in images],['s0','s14','s15','s16'])
        self.assertEqual([s['state_templates'][0] for s in request['image_sample_context']],['static_initial_no_hover_no_focus','accumulated','erase_held','erase_released'])

    def run_gate(self,answer):
        def call(prompt,images):
            self.assertEqual(images,[])
            return {'content':json.dumps(answer),'model':'synthetic-api','finish_reason':'stop','usage':{'total_tokens':10}}
        with tempfile.TemporaryDirectory() as tmp:
            return judge_case_gates(self.compiled,self.rows,self.gates,self.packet,Path(tmp),{'model':'synthetic-api','max_attempts':4},Path(tmp)/'gate',call=call)


if __name__=='__main__':unittest.main()
