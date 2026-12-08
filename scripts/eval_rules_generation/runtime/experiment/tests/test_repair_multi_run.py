import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime.common import write,sha
from scripts.eval_rules_generation.runtime.experiment.repair_multi_run import (
    technical_failure, replay_images, merge_deterministic, attach_judge,verify_supplement_ancestry,invalidated_conditions,
)


class RepairTests(unittest.TestCase):
    def test_only_terminal_technical_failure_retries(self):
        with tempfile.TemporaryDirectory() as name:
            path=Path(name);write(path/'request.json',{})
            write(path/'attempt-01.json',{'validation':'UNRESOLVED','error':{'error_type':'JSONDecodeError'}})
            self.assertTrue(technical_failure(path))
            write(path/'attempt-02.json',{'validation':'UNRESOLVED','error':{'error_type':'ValueError'}})
            self.assertFalse(technical_failure(path))
            write(path/'attempt-02.json',{'validation':'PASS'})
            self.assertFalse(technical_failure(path))

    def test_replay_preserves_image_identity_but_accepts_relocated_bytes(self):
        original={'asset_id':'a1','sample_id':'s1','sha256':'abc','kind':'viewport','path':'attached-image:1'}
        actual={**original,'path':'base/capture.png'}
        self.assertEqual(replay_images({'assets':[original]},{'assets':[actual]}),[actual])
        with self.assertRaises(ValueError):
            replay_images({'assets':[original]},{'assets':[{**actual,'sha256':'changed'}]})

    def test_replay_preserves_shared_attachment_mapping_without_dropping_asset_validation(self):
        a={'asset_id':'a','sample_id':'s0','sha256':'same','kind':'viewport','path':'attached-image:1'}
        b={**a,'asset_id':'b','sample_id':'s1'}
        packet={'assets':[{**a,'path':'a.png'},{**b,'path':'b.png'}]}
        self.assertEqual(len(replay_images({'assets':[a,b]},packet)),1)
        with self.assertRaises(ValueError):replay_images({'assets':[a,{**b,'sha256':'other'}]},packet)

    def test_stable_completion_changes_only_unknown_atoms(self):
        old={'evidence_id':'R.C','atoms':[{'atom_id':'A','verdict':'FAIL','fact_ids':['gate-fact']},{'atom_id':'B','verdict':'UNRESOLVED'}]}
        new={'evidence_id':'R.C','atoms':[{'atom_id':'A','verdict':'PASS'},{'atom_id':'B','verdict':'PASS'}]}
        result=merge_deterministic(old,new)
        self.assertEqual(result['atoms'],[old['atoms'][0],new['atoms'][1]])

    def test_new_deterministic_failure_is_not_overridden_by_fallback(self):
        row={'judge_mode':'fallback','atoms':[{'atom_id':'A','verdict':'FAIL','evidence_refs':['sample:s2']}]}
        result={'verdict':'PASS','reason':'old optional API pass','independent_unresolved':[]}
        actual=attach_judge(row,result,{'atoms':[]})
        self.assertEqual(actual['verdict'],'FAIL')
        self.assertNotIn('J1',[a['atom_id'] for a in actual['atoms']])
        self.assertEqual(actual['prior_judge_result'],result)

    def test_nested_supplements_require_the_exact_original_and_each_parent(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);base=root/'base';one=root/'one';two=root/'two';subject={'output_sha256':'unchanged'}
            original={'subject':subject};write(base/'evidence_packet.json',original)
            first={'subject':subject,'supplement_provenance':{'parent_capture_directory':str(base),'parent_packet_sha256':sha(base/'evidence_packet.json')}}
            write(one/'evidence_packet.json',first)
            second={'subject':subject,'supplement_provenance':{'parent_capture_directory':str(one),'parent_packet_sha256':sha(one/'evidence_packet.json')}}
            write(two/'evidence_packet.json',second)
            verify_supplement_ancestry(second,two,sha(base/'evidence_packet.json'))
            write(one/'evidence_packet.json',{**first,'changed':True})
            with self.assertRaises(ValueError):verify_supplement_ancestry(second,two,sha(base/'evidence_packet.json'))

    def test_exact_judge_reuse_preserves_causal_not_direct_failure(self):
        result={'verdict':'FAIL','reason':'confirmed missing control blocks operation','findings':[],
                'coverage':[{'evidence_refs':['asset:a1']}],'independent_unresolved':[]}
        old={'judge_result':result,'atoms':[{'atom_id':'J1','verdict':'FAIL',
            'model_dependency_failure':True,'upstream':{'condition_id':'C1'},
            'observed_fact':{'type':'API_CONFIRMED_REQUIRED_ERASE_ABSENT'}}]}
        row={'atoms':[{'atom_id':'J1','verdict':'UNRESOLVED'}]}
        actual=attach_judge(row,result,old)['atoms'][0]
        self.assertTrue(actual['model_dependency_failure'])
        self.assertEqual(actual['upstream'],old['atoms'][0]['upstream'])

    def test_identity_correction_invalidates_targets_and_context_not_other_results(self):
        plan={'conditions':[{'evidence_id':'A','targets':['card'],'context_targets':[]},
            {'evidence_id':'B','targets':['text'],'context_targets':['card']},
            {'evidence_id':'C','targets':['body'],'context_targets':[]}]}
        self.assertEqual(invalidated_conditions(plan,['card']),{'A','B'})
        self.assertEqual(invalidated_conditions(plan,[]),set())


if __name__=='__main__':unittest.main()
