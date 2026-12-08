"""One offline regression: changed timing must invalidate cached reduction."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from . import multi_judge as judge
from ..common import write


class ReductionObservationBoundary(unittest.TestCase):
    def test_changed_time_with_identical_window_words_cannot_reuse_reduction(self):
        condition={'evidence_id':'DR-01.C1','required_states':['before','after']}
        samples=[{'sample_id':f's{i}','state_templates':[state],
                  'snapshot':{'targets':{'box':[{'candidate_id':'m1'}]},'actual_elapsed_ms':ms},
                  'asset_ids':[f'a{i}'],'iteration':{},'action_log':[]}
                 for i,(state,ms) in enumerate([('before',0),('after',1000)])]
        envelope={'evidence_id':'DR-01.C1','criterion':{'source_condition':'The change completes after one second.'},
                  'source_fields':{'motion_constraints':'The change completes after one second.'},'samples':samples,
                  'assets':[{'asset_id':f'a{i}','sample_id':f's{i}','kind':'viewport','path':f'{i}.png','sha256':str(i)*64} for i in range(2)],
                  'resolution':{'box':{'status':'RESOLVED','scope_complete':True,'members':[{'candidate_id':'m1'}]}},
                  'invoke_status':'READY_FOR_SUFFICIENCY_VALIDATION'}
        def answer(request):
            return {'evidence_id':request['evidence_id'],'verdict':'PASS','reason':'The observed appearances fit the condition.',
                    'coverage':[{'unit_id':u['unit_id'],'sufficient':True,'reason':'The recorded appearance is visible.',
                                 'evidence_refs':[u['allowed_evidence_refs'][0]]} for u in request['target_state_units']],
                    'findings':[{'kind':'observation','reason':'The object is visible.',
                                 'evidence_refs':[request['allowed_evidence_refs'][0]]}],'independent_unresolved':[]}
        config={'model':'offline-test','accepted_response_models':['offline-test'],'window_max_images':1}
        with tempfile.TemporaryDirectory(prefix='partial-resume-regression-') as temp:
            base=Path(temp);prior=base/'prior';prior.mkdir();observations=[];window_requests=[]
            def accepted(directory,request,response):
                directory.mkdir();write(directory/'request.json',request)
                write(directory/'attempt-01.json',{'validation':'PASS','model':'offline-test','content':json.dumps(response)})
            for index,sample in enumerate(samples):
                request,_=judge.make_request(envelope,condition,[sample],'observe_window')
                window_requests.append(request)
                response=judge.validate_answer(answer(request),request);observations.append(response)
                accepted(prior/f'part-{index+1:03d}',request,response)
            request,_=judge.make_request(envelope,condition,samples,'reduce_windows')
            request.pop('samples');request.pop('shared_facts');request['assets']=[]
            request['window_observations']=observations
            judge.add_reduction_context(request,window_requests)
            request['reduction_boundary']='All windows and exact member/state inventory retained. If observations do not establish a cross-window relation, return UNRESOLVED; do not infer it from per-window PASS.'
            accepted(prior/'reduction',request,answer(request))
            calls=[]
            def offline_call(request,images,capture_dir,out,config,client):
                calls.append(request['mode']);out.mkdir(parents=True);write(out/'request.json',request)
                return judge.validate_answer(answer(request),request)
            with patch.object(judge,'call_judge',offline_call):
                judge.judge_condition(envelope,condition,base,base/'unchanged',config,None,prior)
                self.assertEqual(calls,[])
                self.assertTrue((base/'unchanged/reduction/reuse.json').exists())
                changed=copy.deepcopy(envelope);changed['samples'][1]['snapshot']['actual_elapsed_ms']=60000
                judge.judge_condition(changed,condition,base,base/'changed',config,None,prior)
                self.assertEqual(calls,['observe_window','reduce_windows'])
                self.assertFalse((base/'changed/reduction/reuse.json').exists())


if __name__=='__main__':unittest.main()
