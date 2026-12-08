"""Finite regressions for window-local versus global Evidence references."""
import copy
import unittest
from .. import multi_judge as judge
from ..partial_judge_cache import observation_identity


class ReductionReferenceMapTests(unittest.TestCase):
    def fixtures(self):
        units=[{'unit_id':'u'+str(i),'target':'box','state':state,'member_ids':['m1'],
                'allowed_evidence_refs':['sample:s'+str(i)]} for i,state in enumerate(['before','after'])]
        request={'target_state_units':units,'window_observations':[{'coverage':[{'unit_id':'u0'}]},{'coverage':[{'unit_id':'u0'}]}]}
        windows=[]
        for i,unit in enumerate(units):
            windows.append({'target_state_units':[{**unit,'unit_id':'u0'}],
                'samples':[{'sample_id':'s'+str(i),'state_templates':[unit['state']],
                    'action_log':[{'action':'wait','actual_elapsed_ms':1000*i}],
                    'snapshot':{'actual_elapsed_ms':1000*i,'targets':{'box':[{'candidate_id':'m1'}]}}}]})
        return request,windows

    def test_same_local_identifier_maps_to_distinct_global_units_and_keeps_times(self):
        request,windows=self.fixtures();original_answers=copy.deepcopy(request['window_observations'])
        old_identity=observation_identity(request)
        judge.add_reduction_context(request,windows)
        self.assertEqual([x['unit_mapping'][0]['global_unit_id'] for x in request['window_contexts']],['u0','u1'])
        self.assertEqual(request['window_contexts'][1]['sample_metadata'][0]['snapshot_metadata']['actual_elapsed_ms'],1000)
        self.assertEqual(request['window_observations'],original_answers)
        self.assertNotEqual(observation_identity(request),old_identity)

    def test_missing_state_or_changed_members_cannot_be_mapped(self):
        request,windows=self.fixtures();windows[1]['target_state_units'][0]['member_ids']=['another-object']
        with self.assertRaisesRegex(ValueError,'member scope'):
            judge.add_reduction_context(request,windows)

    def test_retry_names_exact_unit_references_without_supplying_verdict(self):
        request,_=self.fixtures()
        text=judge.retry_feedback(ValueError('sufficient unit lacks its own observation citation: u1'),request)
        self.assertIn('sample:s1',text);self.assertIn('after',text)
        self.assertNotIn('sample:s0',text);self.assertNotIn('"verdict"',text)


if __name__=='__main__':unittest.main()
