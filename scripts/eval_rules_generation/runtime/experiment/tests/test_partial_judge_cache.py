import copy
import tempfile
import unittest
from pathlib import Path
from scripts.eval_rules_generation.runtime.common import write
from scripts.eval_rules_generation.runtime.experiment.partial_judge_cache import observation_identity,reuse,prior_windows,condition_directory


class PartialCacheTests(unittest.TestCase):
    def test_only_attachment_encoding_and_explicit_history_are_ignored(self):
        q={'criterion':'same','samples':[{'sample_id':'s','value':1}],
           'assets':[{'asset_id':'a','sample_id':'s','sha256':'bytes','path':'attached-image:2'}]}
        alias=copy.deepcopy(q);alias['assets'][0].update(path='attached-image:1',source_asset_path='moved.png')
        alias['image_selection']='same bytes';alias['samples'][0]['historical_invalidated_targets']={'unused':[]}
        self.assertEqual(observation_identity(q),observation_identity(alias))
        alias['samples'][0]['value']=2
        self.assertNotEqual(observation_identity(q),observation_identity(alias))

    def test_only_accepted_current_model_reply_can_be_reused(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);prior=root/'prior';q={'evidence_id':'E','samples':[],'assets':[]}
            write(prior/'request.json',q)
            write(prior/'attempt-01.json',{'validation':'UNRESOLVED','model':'m','content':'{"verdict":"PASS"}'})
            config={'model':'m'};validate=lambda value,request:value
            self.assertIsNone(reuse(q,prior,root/'one',config,validate))
            write(prior/'attempt-02.json',{'validation':'PASS','model':'m','content':'{"verdict":"FAIL"}'})
            result=reuse(q,prior,root/'two',config,validate)
            self.assertEqual(result['verdict'],'FAIL');self.assertTrue((root/'two/reuse.json').exists())
            self.assertIsNone(reuse({**q,'evidence_id':'other'},prior,root/'three',config,validate))

    def test_resumed_reply_keeps_original_api_provenance_and_rejects_tampering(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);prior=root/'prior';q={'evidence_id':'E','samples':[],'assets':[]}
            write(prior/'request.json',q)
            write(prior/'attempt-01.json',{'validation':'PASS','model':'m','content':'{"verdict":"FAIL"}'})
            validate=lambda value,request:value
            reuse(q,prior,root/'once',{'model':'m'},validate)
            self.assertEqual(reuse(q,root/'once',root/'twice',{'model':'m'},validate)['verdict'],'FAIL')
            write(prior/'attempt-01.json',{'validation':'PASS','model':'m','content':'{"verdict":"PASS"}'})
            self.assertIsNone(reuse(q,root/'once',root/'changed',{'model':'m'},validate))

    def test_matching_partial_windows_keep_every_remaining_sample(self):
        with tempfile.TemporaryDirectory() as name:
            prior=Path(name);samples=[{'sample_id':str(i),'value':i} for i in range(4)]
            make=lambda env,condition,selected,mode:({'mode':mode,'samples':selected,'assets':[]},[])
            write(prior/'part-001/request.json',make({},None,samples[:2],'observe_window')[0])
            windows,offset=prior_windows({'samples':samples},{},prior,make)
            self.assertEqual(offset,2);self.assertEqual(windows[0]+samples[offset:],samples)
            samples[0]['value']='changed'
            self.assertEqual(prior_windows({'samples':samples},{},prior,make),([],0))

    def test_unreached_condition_finds_older_request_but_current_request_takes_priority(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);older=root/'older';newer=root/'newer'
            write(older/'run_manifest.json',{})
            write(newer/'run_manifest.json',{'parent_run':str(older)})
            write(older/'judge/E/part-001/request.json',{'samples':[]})
            self.assertEqual(condition_directory(newer,'E'),older/'judge/E')
            write(newer/'judge/E/part-001/request.json',{'samples':['changed']})
            self.assertEqual(condition_directory(newer,'E'),newer/'judge/E')


if __name__=='__main__':unittest.main()
