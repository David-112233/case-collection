import copy,unittest
from pathlib import Path
from scripts.eval_rules_generation.preparation.evidence_packet import judge_handoff
from scripts.eval_rules_generation.preparation.multi_case.compat import isolated
from scripts.eval_rules_generation.runtime.experiment.multi_handoff import scoped_handoff
from scripts.eval_rules_generation.runtime.experiment.multi_judge import make_request

class ReadonlyHandoffTests(unittest.TestCase):
    def test_identical_values_and_original_packet_not_modified(self):
        condition={'evidence_id':'R.C','judge_request_plan':{'source_condition':'whole original'},'targets':['wanted'],'context_targets':['wanted'],'source_fields':['layout'],'required_states':['static']}
        plan={'case_id':'test','sources':{'input_sha256':'abc'},'conditions':[condition]}
        packet={'case_id':'test','plan_sources':plan['sources'],'subject':{'input_sha256':'abc','subject_kind':'model_output'},
            'input_fields':{'layout':'original'},'resolution':{'targets':{'wanted':{'members':[{'candidate_id':'c'}]}}},
            'conditions':[{'evidence_id':'R.C','sample_ids':['s'],'capture_gaps':[],'capture_status':'CAPTURED'}],
            'samples':[{'sample_id':'s','state_templates':['static'],'snapshot':{'targets':{'wanted':[{'candidate_id':'c','text_raw':'entire text','computed_style':{'color':'red'}}],'unrelated':[{'candidate_id':'u'}]}},'asset_ids':['a','b']}],
            'assets':[{'asset_id':'a','sample_id':'s','kind':'viewport','path':'original.png','sha256':'hash'},
                      {'asset_id':'b','sample_id':'s','kind':'target_context','logical_targets':['unrelated'],'path':'other.png','sha256':'other'}]}
        before=copy.deepcopy(packet)
        original=isolated(judge_handoff,validate_packet=lambda *a:None,validate_resolution=lambda *a,**k:None)
        optimized=isolated(scoped_handoff,validate_resolution=lambda *a,**k:None)
        expected=original(plan,packet,'R.C',Path('.'));actual=optimized(plan,packet,'R.C',Path('.'))
        self.assertEqual(actual,expected)
        actual.update(known_sampling_limits=[],execution_coverage_status='PASS')
        make_request(actual,condition,actual['samples'])
        self.assertEqual(packet,before)

if __name__=='__main__':unittest.main()
