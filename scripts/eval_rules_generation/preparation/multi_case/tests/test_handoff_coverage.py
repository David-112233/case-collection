import unittest
from scripts.eval_rules_generation.preparation.multi_case.coverage import audit_steps
from scripts.eval_rules_generation.preparation.multi_case.handoff import condition_sampling_limits


class HandoffCoverage(unittest.TestCase):
    def test_partial_repeated_capture_is_an_actual_gap(self):
        plan={'state_templates':{'phase':{'scenario':'walk'}},
              'scenarios':{'walk':{'driver':'action_sequence','steps':[
                  {'action':'capture','capture_states':['phase']},
                  {'action':'capture','capture_states':['phase']}]}},
              'conditions':[{'evidence_id':'DR-01.C1','required_states':['phase']} ]}
        packet={'collector_status':'CAPTURE_COMPLETED',
                'conditions':[{'evidence_id':'DR-01.C1','capture_status':'CAPTURED','capture_gaps':[]}],
                'samples':[{'sample_id':'s0','state_templates':['phase'],'iteration':{'step_index':0},'action_log':[]}]}
        audit=audit_steps(plan,packet)
        self.assertEqual(packet['collector_status'],'INCOMPLETE')
        self.assertEqual(audit['missing_scheduled_captures'][0]['step_index'],1)
        self.assertNotIn('verdict',packet['conditions'][0])

    def test_limits_are_filtered_by_evidence_without_becoming_verdicts(self):
        relevant={'id':'generation','affected_evidence':['DR-01.C1'],'reason':'unknown generation'}
        other={'id':'other','conditions':['SR-01.C1']}
        plan={'conditions':[{'evidence_id':'DR-01.C1'}],'sampling':{'sampling_gaps':[relevant,other]}}
        result=condition_sampling_limits(plan,{'known_sampling_limits':[relevant]},'DR-01.C1')
        self.assertEqual(result,[relevant])
        self.assertNotIn('verdict',result[0])


if __name__=='__main__':unittest.main()
