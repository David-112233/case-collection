import copy
import unittest
from .case116_presence import apply, drawing_precondition
from .multi_judge import apply_result


class PresenceTests(unittest.TestCase):
    def test_exact_causal_scope_preserves_independent_drawing(self):
        ids=['SR-05.C1','SR-05.C2','DR-03.C1','DR-03.C2','DR-03.C3','DR-01.C1']
        rows=[{'evidence_id':eid,'atoms':[{'atom_id':'J1','verdict':'UNRESOLVED'}],
               'judge_required':True,'verdict':'UNRESOLVED'} for eid in ids]
        cert={'answer':{'fact':{'reason':'API confirmed absent'}},'actual_image_refs':['asset:a0'],
              'certificate_path':'certificate.json','certificate_sha256':'hash',
              'subject':{'output_sha256':'subject'}}
        original=copy.deepcopy(rows);result=apply(rows,cert,apply_result)
        self.assertEqual(rows,original)
        by={r['evidence_id']:r for r in result}
        self.assertEqual(by['SR-05.C1']['verdict'],'FAIL')
        self.assertNotIn('model_dependency_failure',by['SR-05.C1']['atoms'][0])
        for eid in ['SR-05.C2','DR-03.C2','DR-03.C3']:
            self.assertTrue(by[eid]['atoms'][0]['model_dependency_failure'])
            self.assertFalse(by[eid]['judge_required'])
        self.assertEqual(by['DR-03.C1'],original[2])
        self.assertEqual(by['DR-01.C1'],original[5])

    def test_precondition_keeps_source_and_actual_drawing_observations(self):
        source={'evidence_id':'DR-03.C1','source_check':'清除前已在多个分散格点确认可保留的绘制痕迹',
                'judge_request_plan':{'source_condition':'complete original'},'source_fields':['motion'],
                'required_states':['held'],'targets':['erase']}
        donor={'evidence_id':'DR-02.C1','required_states':['before','left','accumulated'],
               'targets':['drawing','cells'],'context_targets':['device','drawing','cells']}
        plan={'conditions':[source,donor]};envelope={'samples':[{'sample_id':'s1'}],
            'known_sampling_limits':[{'type':'FINITE'}],'criterion':{'source_condition':'other'},'resolution':{'drawing':{}}}
        def bound(*args):
            self.assertEqual(args[2],'DR-02.C1');return envelope
        request,condition=drawing_precondition(bound,plan,{'input_fields':{'motion':'original'}},'capture')
        self.assertEqual(request['criterion'],source['judge_request_plan'])
        self.assertEqual(request['samples'],envelope['samples'])
        self.assertEqual(request['known_sampling_limits'],envelope['known_sampling_limits'])
        self.assertEqual(condition['required_states'],donor['required_states'])
        self.assertEqual(source['required_states'],['held'])


if __name__=='__main__':unittest.main()
