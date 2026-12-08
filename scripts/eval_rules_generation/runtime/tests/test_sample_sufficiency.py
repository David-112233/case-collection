import copy
import unittest
from scripts.eval_rules_generation.runtime.sample_sufficiency import sample_capture_sufficient, sample_capture_review

class TimedCaptureTests(unittest.TestCase):
    def sample(self):
        return {'capture_status':'CAPTURED','stability':{'status':'OBSERVED_AT_ACTUAL_TIME'},
            'state_templates':['click.intermediate'],
            'action_log':[{'action':'click','observed_interval_ms':[1000,1010]},{'action':'capture'}],
            'timed_observation':{'contract_version':'timed-observation/1.0','clock':'driver_monotonic_ms',
                'state':'click.intermediate','declaration':{'origin_action':'click','window_ms':[0,150],'max_dom_image_delay_ms':100},
                'trigger_action_index':0,'trigger_interval_ms':[1000,1010],
                'dom_interval_ms':[1040,1050],'image_interval_ms':[1055,1100]}}
    def test_stable_route_unchanged(self):
        self.assertTrue(sample_capture_sufficient({'capture_status':'CAPTURED','stability':{'status':'PASS'}}))
    def test_observed_time_alone_never_enough(self):
        s=self.sample();s.pop('timed_observation');self.assertFalse(sample_capture_sufficient(s))
    def test_bounded_actual_capture_admitted_without_claiming_stability(self):
        self.assertEqual(sample_capture_review(self.sample())['status'],'TIMING_VERIFIED')
    def test_late_image_rejected(self):
        s=self.sample();s['timed_observation']['image_interval_ms']=[1140,1151];self.assertFalse(sample_capture_sufficient(s))
    def test_late_dom_rejected(self):
        s=self.sample();s['timed_observation']['dom_interval_ms']=[1151,1152];self.assertFalse(sample_capture_sufficient(s))
    def test_trigger_interval_is_conservative(self):
        s=self.sample();s['timed_observation']['image_interval_ms']=[1140,1155]
        # 1155 is within 150ms of the END but outside 150ms of the START.
        self.assertFalse(sample_capture_sufficient(s))
    def test_forged_or_mixed_clock_rejected(self):
        s=self.sample();s['timed_observation']['clock']='browser_performance_ms';self.assertFalse(sample_capture_sufficient(s))
        s=self.sample();s['timed_observation']['trigger_interval_ms']=[1001,1010];self.assertFalse(sample_capture_sufficient(s))
    def test_later_trigger_rejected(self):
        s=self.sample();s['action_log'].append({'action':'click','observed_interval_ms':[1020,1030]});self.assertFalse(sample_capture_sufficient(s))
    def test_multiple_states_and_incomplete_capture_rejected(self):
        s=self.sample();s['state_templates'].append('other');self.assertFalse(sample_capture_sufficient(s))
        s=self.sample();s['capture_status']='INCOMPLETE';self.assertFalse(sample_capture_sufficient(s))
    def test_nonfinite_boolean_and_excess_latency_rejected(self):
        for value in ([float('nan'),1100],[True,1100],[-1,1100]):
            s=self.sample();s['timed_observation']['image_interval_ms']=value;self.assertFalse(sample_capture_sufficient(s))
        s=self.sample();s['timed_observation']['declaration']['max_dom_image_delay_ms']=20;self.assertFalse(sample_capture_sufficient(s))

if __name__=='__main__':unittest.main()
