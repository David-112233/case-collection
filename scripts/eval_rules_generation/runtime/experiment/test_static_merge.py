import hashlib,json,tempfile,unittest
from pathlib import Path
from .supplement_static import merge,STATIC
from ...preparation.compiler import digest
from ...preparation.policy import read_json
from ...preparation.multi_case.storage import save_json

class StaticMergeTest(unittest.TestCase):
    def test_old_ids_bytes_and_dynamic_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            case=Path(tmp);base=case/'base';patch=case/'patch';out=case/'merged'
            base.mkdir();patch.mkdir()
            plan={'state_templates':{STATIC:{'scenario':'static','iterate':'none'},'dynamic':{'scenario':'dynamic','iterate':'none'}},
                  'scenarios':{'static':{'driver':'capture_initial'},'dynamic':{'driver':'capture_initial'}},
                  'conditions':[{'evidence_id':k,'required_states':[state],'targets':['x'],'context_targets':['x'],'applicability':None,'judge_request_plan':None} for k,state in [('S',STATIC),('D','dynamic')]]}
            plan_path=case/'plan.json';save_json(plan_path,plan)
            certificate={'targets':{'x':{'status':'RESOLVED','members':[{'candidate_id':'m0'}]}}}
            def write_packet(folder,states):
                samples=[];assets=[]
                for i,state in enumerate(states):
                    raw=(state+str(folder)).encode();name='view'+str(i)+'.png';(folder/name).write_bytes(raw)
                    assets.append({'asset_id':f'a{i:05d}','sample_id':f's{i:04d}','path':name,'sha256':hashlib.sha256(raw).hexdigest(),'kind':'viewport'})
                    samples.append({'sample_id':f's{i:04d}','state_templates':[state],'iteration':{},'snapshot':{'targets':{'x':[{'candidate_id':'m0'}]}},'capture_status':'CAPTURED','asset_ids':[f'a{i:05d}'],'action_log':[],'stability':{'status':'PASS' if folder==patch else 'OBSERVED_AT_ACTUAL_TIME'}})
                packet={'contract_version':'independent-evidence-packet/1.0','case_id':'fake','subject':{'subject_kind':'model_output','case_id':'fake','output_sha256':'same','model_id':'synthetic'},'input_fields':{},'plan_sha256':digest(plan_path),'plan_sources':{},'resolution':certificate,'samples':samples,'assets':assets,'conditions':[],'collector_status':'INCOMPLETE','formal_final_score':None}
                save_json(folder/'evidence_packet.json',packet);(folder/'original.html').write_text('<body>synthetic</body>')
            write_packet(base,[STATIC,'dynamic']);write_packet(patch,[STATIC]);original=digest(base/'evidence_packet.json')
            merge(case,base,patch,out,plan_path);result=read_json(out/'evidence_packet.json')
            self.assertEqual(digest(base/'evidence_packet.json'),original)
            self.assertEqual([s['sample_id'] for s in result['samples']],['s0000','s0001','s0002'])
            self.assertEqual(result['conditions'][0]['sample_ids'],['s0002'])
            self.assertEqual(result['conditions'][1]['sample_ids'],['s0001'])
            self.assertEqual(result['samples'][0]['stability']['status'],'OBSERVED_AT_ACTUAL_TIME')
            for a in result['assets']:self.assertEqual(digest(out/a['path']),a['sha256'])
            changed=read_json(patch/'evidence_packet.json')
            changed['resolution']['targets']['x']['members']=[{'candidate_id':'another-object'}]
            save_json(patch/'evidence_packet.json',changed)
            with self.assertRaisesRegex(ValueError,'unapproved target identity change'):
                merge(case,base,patch,case/'forbidden-retarget',plan_path,allowed_identity_updates=['x'])
            changed['resolution']['targets']['x']['members']=[{'candidate_id':'m0'}]
            save_json(patch/'evidence_packet.json',changed)
            old=read_json(base/'evidence_packet.json');old['resolution']['targets']['x']={'status':'UNRESOLVED','members':[]}
            for s in old['samples']:s['snapshot']['targets']['x']=[]
            save_json(base/'evidence_packet.json',old)
            repaired=case/'identity-repaired'
            merge(case,base,patch,repaired,plan_path,allowed_identity_updates=['x'])
            current=read_json(repaired/'evidence_packet.json')
            self.assertEqual(current['samples'][0]['historical_unresolved_targets']['x']['observed_rows'],[])
            self.assertNotIn('x',current['samples'][0]['snapshot']['targets'])
            self.assertEqual(current['conditions'][0]['capture_status'],'CAPTURED')
            self.assertEqual(current['conditions'][1]['capture_status'],'INCOMPLETE')

if __name__=='__main__':unittest.main()
