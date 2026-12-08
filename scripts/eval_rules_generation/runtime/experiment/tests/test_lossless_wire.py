import copy
import json
import unittest

from scripts.eval_rules_generation.runtime.experiment.lossless_wire import compact_request,expand_request


class LosslessWireTests(unittest.TestCase):
    def request(self,count=3750):
        nodes=[{'candidate_id':'cell-'+str(i),'selector':'body > main > div > label:nth-child('+str(i+1)+')',
                'box':{'x':i%75*5,'y':i//75*5,'width':5,'height':5},'style':{'fact_ref':'style1'},'text':''} for i in range(count)]
        nodes[0]['optional']=None  # Distinguish present null and absent field.
        return {'evidence_id':'synthetic','resolution':{'cells':{'members':nodes,'candidates':[n['candidate_id'] for n in nodes],'scope_complete':True}},
            'samples':[{'sample_id':'s0','snapshot':{'targets':{'cells':nodes}}},
                       {'sample_id':'s1','snapshot':{'targets':{'cells':copy.deepcopy(nodes)}}}],
            'target_state_units':[{'unit_id':'u0','member_ids':[n['candidate_id'] for n in nodes]},
                                  {'unit_id':'u1','member_ids':[n['candidate_id'] for n in nodes]}],
            'shared_facts':{'style1':{'display':'block'}},'allowed_evidence_refs':['sample:s0','sample:s1'],
            'known_sampling_limits':['Finite observed interaction states.']}

    def test_every_member_field_state_and_missing_property_round_trips(self):
        original=self.request();frozen=copy.deepcopy(original);packed=compact_request(original)
        self.assertEqual(expand_request(packed),original);self.assertEqual(original,frozen)
        self.assertLess(len(json.dumps(packed)),len(json.dumps(original))//4)
        self.assertEqual(len(packed['wire_lossless']['member_scopes']),1)

    def test_empty_and_duplicate_groups_are_preserved_in_actual_order(self):
        original=self.request(2);original['samples'][0]['snapshot']['targets']['empty']=[]
        original['samples'][0]['snapshot']['targets']['cells'].append(copy.deepcopy(original['samples'][0]['snapshot']['targets']['cells'][0]))
        self.assertEqual(expand_request(compact_request(original)),original)

    def test_tampered_column_cannot_claim_lossless(self):
        packed=compact_request(self.request(2));packed['wire_lossless']['original_request_sha256']='0'*64
        with self.assertRaises(ValueError):expand_request(packed)

    def test_compacting_twice_does_not_nest_or_drop_protocol(self):
        packed=compact_request(self.request(2));self.assertEqual(compact_request(packed),packed)


if __name__=='__main__':unittest.main()
