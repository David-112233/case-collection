import unittest
from scripts.eval_rules_generation.runtime.experiment.paint_carrier import validate_identity,validate_paint,identity_request,certified_base_color

class CertificateTests(unittest.TestCase):
    def test_identity_retains_container_text_and_actual_children(self):
        nodes=[{'candidate_id':'whole','text_raw':'Actual title and footer','child_ids':['child']},
               {'candidate_id':'child','text_raw':'','child_ids':[]}]
        packet={'resolution':{'inventory':{'candidates':nodes}},'assets':[{'sample_id':'s0','asset_id':'a0','kind':'viewport'}]}
        request,_=identity_request(packet,{'sample_id':'s0'},'card','Whole composed card')
        self.assertEqual(request['candidates'],nodes)
        good={'target':'card','status':'RESOLVED','candidate_id':'whole','reason':'Observed composition.','evidence_refs':['sample:s0','asset:a0']}
        self.assertEqual(validate_identity(good,request),good)
        self.assertEqual(validate_identity({**good,'evidence_refs':['asset:a0']},request)['status'],'RESOLVED')
        with self.assertRaises(ValueError):validate_identity({**good,'candidate_id':'invented'},request)
        with self.assertRaises(ValueError):validate_identity({**good,'evidence_refs':['asset:other']},request)

    def test_paint_certificate_cannot_choose_new_target_or_omit_image(self):
        req={'evidence_id':'S.C1','sample_id':'s0','candidate_id':'n0','allowed_evidence_refs':['sample:s0','asset:a0']}
        answer={'evidence_id':'S.C1','sample_id':'s0','candidate_id':'n0','base_surface_reliable':True,
                'reason':'Observed base and separate decoration.','evidence_refs':['sample:s0','asset:a0']}
        self.assertEqual(validate_paint(answer,req),answer)
        with self.assertRaises(ValueError):validate_paint({**answer,'candidate_id':'n1'},req)
        with self.assertRaises(ValueError):validate_paint({**answer,'evidence_refs':['sample:s0']},req)
        uncertain={**answer,'base_surface_reliable':None,'evidence_refs':[]}
        self.assertIsNone(validate_paint(uncertain,req)['base_surface_reliable'])

    def test_base_color_preserves_opaque_numeric_predicate_and_alpha_unknown(self):
        from scripts.eval_rules_generation.runtime.deterministic_evaluator import FactGap
        assertion={'predicate':'color_close','expected':'#fff','tolerance':{'maximum_delta_e00':2}}
        sample={'sample_id':'s0','asset_ids':['a0']}
        node={'candidate_id':'n0','status':'CAPTURED','has_box':True,'computed_style':{'opacity':'1','backgroundColor':'rgb(255,255,255)','backgroundImage':'decorative layer'},'ancestry':[]}
        certificate={'sample_id':'s0','candidate_id':'n0','base_surface_reliable':True}
        self.assertEqual(certified_base_color(assertion,sample,node,certificate)['verdict'],'PASS')
        node['computed_style']['backgroundColor']='rgb(0,0,0)'
        self.assertEqual(certified_base_color(assertion,sample,node,certificate)['verdict'],'FAIL')
        node['computed_style']['backgroundColor']='rgba(255,255,255,0.5)'
        self.assertEqual(certified_base_color(assertion,sample,node,certificate)['verdict'],'UNRESOLVED')
        with self.assertRaises(FactGap):certified_base_color(assertion,sample,node,{**certificate,'base_surface_reliable':False})

    def test_identity_correction_keeps_old_facts_history_and_unaffected_links(self):
        import hashlib,tempfile
        from pathlib import Path
        from scripts.eval_rules_generation.runtime.common import write,read,sha
        from scripts.eval_rules_generation.runtime.experiment.paint_carrier import merge_identity_correction
        from scripts.eval_rules_generation.preparation.evidence_packet import link_conditions
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);state='static_initial_no_hover_no_focus'
            plan={'state_templates':{state:{'scenario':'static','iterate':'none'}},'scenarios':{'static':{'driver':'capture_initial'}},
                  'conditions':[{'evidence_id':eid,'required_states':[state],'targets':[target],'context_targets':[],
                     'applicability':None,'judge_request_plan':None} for eid,target in [('Sx','x'),('Sy','y')]]}
            write(root/'plan.json',plan)
            for name,member in [('base','wrong'),('patch','correct')]:
                folder=root/name;folder.mkdir();(folder/'view.png').write_bytes(name.encode());(folder/'original.html').write_text('synthetic fixture')
                resolution={'targets':{'x':{'status':'RESOLVED','members':[{'candidate_id':member}]},'y':{'status':'RESOLVED','members':[{'candidate_id':'other'}]}}}
                sample={'sample_id':'s0000','state_templates':[state],'iteration':{},'snapshot':{'targets':{'x':[{'candidate_id':member}],'y':[{'candidate_id':'other'}]}},'capture_status':'CAPTURED','asset_ids':['a00000'],'action_log':[],'stability':{'status':'PASS'}}
                packet={'contract_version':'independent-evidence-packet/1.0','case_id':'synthetic','subject':{'subject_kind':'model_output','case_id':'synthetic','output_sha256':'same','model_id':'fixture'},'input_fields':{},'plan_sha256':sha(root/'plan.json'),'plan_sources':{},'resolution':resolution,'samples':[sample],
                    'assets':[{'asset_id':'a00000','sample_id':'s0000','path':'view.png','sha256':sha(folder/'view.png'),'kind':'viewport'}],
                    'conditions':link_conditions(plan,[sample],resolution),'collector_status':'CAPTURE_COMPLETED','formal_final_score':None}
                write(folder/'evidence_packet.json',packet)
            before=sha(root/'base/evidence_packet.json')
            merge_identity_correction(root/'base',root/'patch',root/'out',root/'plan.json',['x'],{'synthetic_certificate':'program-validated'})
            result=read(root/'out/evidence_packet.json');self.assertEqual(sha(root/'base/evidence_packet.json'),before)
            self.assertNotIn('x',result['samples'][0]['snapshot']['targets'])
            self.assertEqual(result['samples'][0]['historical_invalidated_targets']['x']['observations'][0]['candidate_id'],'wrong')
            links={c['evidence_id']:c['sample_ids'] for c in result['conditions']}
            self.assertEqual(links,{'Sx':['s0001'],'Sy':['s0000']})
            for asset in result['assets']:self.assertEqual(sha(root/'out'/asset['path']),asset['sha256'])

if __name__=='__main__':unittest.main()
