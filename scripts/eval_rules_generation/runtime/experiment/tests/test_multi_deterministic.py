import unittest
from scripts.eval_rules_generation.runtime.experiment.multi_deterministic import scalar,relational

TOL={'absolute_px':1,'relative_fraction':0.01}


class DeclarationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.node={'candidate_id':'x','kind':'element','status':'CAPTURED','has_box':True,
            'box_document':{'x':0,'y':0,'width':96,'height':48},'layout':{'offset_width':80},
            'computed_style':{'paddingTop':'10px'},'text_raw':'A B'}
        self.sample={'sample_id':'s','snapshot':{'state':{'root_font_px':16,'viewport':{'width':960}}}}

    def test_untransformed_layout_uses_observed_offset_not_transformed_rect(self):
        result=scalar(None,{'property':'layout.untransformed_border_box.width_px','predicate':'number_close','expected':80,'tolerance':TOL},self.sample,self.node)
        self.assertEqual(result['verdict'],'PASS');self.assertEqual(result['observed'],80)
        del self.node['layout']
        self.assertEqual(scalar(None,{'property':'layout.untransformed_border_box.width_px','predicate':'number_close','expected':80,'tolerance':TOL},self.sample,self.node)['verdict'],'UNRESOLVED')

    def test_padding_and_rem_use_captured_values(self):
        for prop,predicate,expected in [('computed_padding_top_px','number_close',10),('rect.width_px','rem_close',6)]:
            self.assertEqual(scalar(None,{'property':prop,'predicate':predicate,'expected':expected,'tolerance':TOL},self.sample,self.node)['verdict'],'PASS')

    def test_viewport_ratio_uses_current_observed_viewport(self):
        owner=self
        class Facts:
            def nodes(self,sample,target):return [owner.node]
        result=relational(Facts(),{'property':'card_height_vs_viewport_width','predicate':'ratio_close','targets':['card'],'expected':0.05,'tolerance':TOL},self.sample)
        self.assertEqual(result[0]['verdict'],'PASS')


if __name__=='__main__':unittest.main()
