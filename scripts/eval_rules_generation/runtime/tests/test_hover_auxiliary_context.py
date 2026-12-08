import unittest
from scripts.eval_rules_generation.runtime.api_judge import portable_request,wire_request

class HoverAuxiliaryContext(unittest.TestCase):
    def envelope(self):
        return {'criterion':{},'resolution':{'cards':{'members':[{'candidate_id':'a'},{'candidate_id':'b'}]}},'samples':[{'sample_id':'s1','iteration':{'member_id':'a'},'snapshot':{'targets':{'cards':[{'candidate_id':'a'},{'candidate_id':'b'}],'lines':[{'candidate_id':'la','parent_member_id':'a','computed_style':{'opacity':'1'}},{'candidate_id':'lb','parent_member_id':'b','computed_style':{'opacity':'0'}}]}},'asset_ids':['v','a','b']}],'assets':[{'asset_id':'v','kind':'viewport','path':'v.png'},{'asset_id':'a','kind':'target','candidate_id':'a','path':'a.png'},{'asset_id':'b','kind':'target','candidate_id':'b','path':'b.png'}]}
    def test_active_subject_only_but_complete_context_and_inventory(self):
        original=self.envelope();req=portable_request(original)
        self.assertEqual(req['samples'][0]['snapshot']['targets']['cards'],[{'candidate_id':'a'}])
        self.assertEqual(req['samples'][0]['snapshot']['targets']['lines'],original['samples'][0]['snapshot']['targets']['lines'])
        self.assertEqual(req['resolution'],original['resolution'])
        self.assertEqual(req['samples'][0]['asset_ids'],['v','a'])
        self.assertEqual(len(original['samples'][0]['snapshot']['targets']['cards']),2)
    def test_wire_retains_other_member_opacity_and_parent_identity(self):
        wire=wire_request(portable_request(self.envelope()))
        nodes=wire['samples'][0]['snapshot']['targets']['lines']
        self.assertEqual([n['parent_member_id'] for n in nodes],['a','b'])
        self.assertEqual([wire['shared_facts'][n['computed_style']['fact_ref']]['opacity'] for n in nodes],['1','0'])
    def test_no_iteration_keeps_all_subjects(self):
        source=self.envelope();source['samples'][0].pop('iteration')
        self.assertEqual(portable_request(source)['samples'][0]['snapshot']['targets']['cards'],source['samples'][0]['snapshot']['targets']['cards'])
if __name__=='__main__':unittest.main()
