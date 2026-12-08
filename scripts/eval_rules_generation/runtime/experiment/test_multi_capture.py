import unittest
from .multi_resolver import make_config,resolve_inventory
from .multi_capture import certificate_from_assignments,guarded_locator

def node(cid,tag,parent,x,text=''):
    return {'candidate_id':cid,'kind':'element','selector':'html > body' if cid=='body' else '#'+cid,'tag':tag,'parent_id':parent,'child_ids':[],
            'document_order':x,'text_normalized':text,'text_raw':text,'attributes':{},'box_document':{'x':x,'y':0,'width':10,'height':10},'rendered':True}

class MultiCaptureTests(unittest.TestCase):
    def fixture(self):
        ref={'case_id':'synthetic','features':[{'ref':'p','kind':'element','tag':'body','parent_ref':None,'text_normalized':'','box_document':{'x':0,'y':0,'width':10,'height':10}},
            {'ref':'r1','kind':'element','tag':'li','parent_ref':'p','text_normalized':'A','box_document':{'x':1,'y':0,'width':10,'height':10}}]}
        reg={'case_id':'synthetic','targets':{'page':{'cardinality':'single','description':'page','gt_binding':{'members':[{'ref':'p'}]},'model_identity_plan':{'semantic_parent':None}},
            'items':{'cardinality':'group','description':'all items','gt_binding':{'members':[{'ref':'r1'}]},'model_identity_plan':{'semantic_parent':'page'}}}}
        inv={'candidates':[node('body','body',None,0),node('b','li','body',1,'wrong'),node('extra','li','body',2,'extra')],'viewport':{'width':1280,'height':900}}
        return inv,reg,ref,{'output_sha256':'x'}

    def test_extra_wrong_members_retained(self):
        inv,reg,ref,subject=self.fixture();out=resolve_inventory(inv,reg,ref,subject,make_config(reg,ref))
        self.assertEqual([x['candidate_id'] for x in out['targets']['items']['members']],['b','extra'])
        self.assertEqual(out['targets']['items']['status'],'RESOLVED')
        self.assertNotIn('gt_selector',str(out))

    def test_api_invented_selector_not_accepted(self):
        inv,reg,ref,subject=self.fixture()
        with self.assertRaises(ValueError):certificate_from_assignments(inv,reg,subject,{'page':{'candidate_ids':['invented']},'items':{'candidate_ids':[]}})

    def test_api_empty_scope_not_resolved(self):
        inv,reg,ref,subject=self.fixture();out=certificate_from_assignments(inv,reg,subject,{k:{'candidate_ids':[],'status':'RESOLVED','scope_complete':True} for k in reg['targets']})
        self.assertTrue(all(x['status']=='UNRESOLVED' for x in out['targets'].values()))

    def test_unresolved_target_cannot_be_clicked(self):
        class R:certificate={'targets':{'x':{'status':'UNRESOLVED','members':[{'candidate_id':'a','selector':'#a'}]}}}
        with self.assertRaisesRegex(ValueError,'EVAL-ASSIGN-FAIL'):guarded_locator(R(),{'target':'x'})

if __name__=='__main__':unittest.main()
