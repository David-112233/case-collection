"""Real Chromium synthetic font-scope counterexamples; no model output/API."""
import copy
import importlib.util
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime import supplemental_facts as facts

ROOT=Path(__file__).resolve().parents[4]
PROOF=ROOT/'evaluations/R02_20261117_static-v3/cases/case-213-T1/evaluation/preparation/case_program_proofs.py'


class SemanticFontScopesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw=sync_playwright().start();cls.browser=cls.pw.chromium.launch(headless=True)
        spec=importlib.util.spec_from_file_location('case213_font_scope_test',PROOF)
        cls.proof=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.proof)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pw.stop()

    def setUp(self):
        self.context=self.browser.new_context();self.addCleanup(self.context.close)
        self.page=self.context.new_page()
        self.certificate={'targets':{key:{'status':'RESOLVED','scope_complete':True,'members':[
            {'candidate_id':key,'selector':selector,'kind':'element'}]}
            for key,selector in [('explanation','#explanation'),('explanation.code','#code'),
                                  ('explanation.last','#closing'),('article_link','#link')]}}
        self.scopes={'explanation':{'exclude_targets':['explanation.code','explanation.last']},
                     'explanation.last':{'exclude_targets':['article_link']}}

    def document(self,wrapped=False,wrong_font=False,hidden=False):
        opening='Opening sentence.'
        closing='Closing prose <a id="link">link text</a>!'
        if wrapped:
            opening='<p><span>Opening </span><span'+(' style="font-family:Consolas"' if wrong_font else '')+'>sentence.</span></p>'
            closing='<span>Closing prose </span><a id="link"><span>link text</span></a><span>!</span>'
        if hidden:opening+='<span style="display:none">Unmeasured prose</span>'
        self.page.set_content('<style>aside{font-family:Arial}pre,a{font-family:Consolas}</style>'
            '<aside id="explanation">'+opening+'\n<pre id="code">Code sample</pre>'
            '<strong id="closing">'+closing+'</strong></aside>')
        self.page.screenshot()

    def capture(self):
        before=self.page.content()
        result=facts.capture(self.page,self.certificate,list(self.certificate['targets']),
                             {'enabled':True,'font_scopes':self.scopes})
        self.assertEqual(self.page.content(),before)
        return result

    def verdict(self,captured,key):
        member=captured[key]['members'][0]
        observation={'member':member,'node':{'status':'CAPTURED','has_box':True},
                     'candidate_id':key,'state':'synthetic','sample_id':'s1'}
        return self.proof._font([observation],'Arial',self.scopes[key]['exclude_targets'],key)[0]

    def test_gt_shaped_and_p_span_wrapped_prose_are_equivalent(self):
        for wrapped in [False,True]:
            self.document(wrapped=wrapped);captured=self.capture()
            for key in self.scopes:
                self.assertEqual(self.verdict(captured,key),'PASS')
                scope=captured[key]['members'][0]['semantic_platform_fonts']
                self.assertTrue(scope['coverage_complete'])
                self.assertEqual({f['familyName'] for f in scope['fonts']},{'Arial'})
            first=captured['explanation']['members'][0]
            self.assertNotIn('Code sample',''.join(n['text'] for n in first['semantic_platform_fonts']['nodes']))
            if wrapped:self.assertFalse(first['text']['direct_text'].strip())

    def test_wrong_font_inside_wrapper_never_passes(self):
        self.document(wrapped=True,wrong_font=True);captured=self.capture()
        scope=captured['explanation']['members'][0]['semantic_platform_fonts']
        self.assertTrue(scope['coverage_complete'])
        self.assertEqual({f['familyName'] for f in scope['fonts']},{'Arial','Consolas'})
        self.assertEqual(self.verdict(captured,'explanation'),'UNRESOLVED')
        self.assertEqual(self.verdict(captured,'explanation.last'),'PASS')

    def test_hidden_nonempty_node_is_retained_and_blocks_complete_scope(self):
        self.document(wrapped=True,hidden=True);captured=self.capture()
        scope=captured['explanation']['members'][0]['semantic_platform_fonts']
        hidden=next(n for n in scope['nodes'] if n['text']=='Unmeasured prose')
        self.assertEqual(hidden['status'],'UNRESOLVED')
        self.assertFalse(scope['coverage_complete'])
        self.assertEqual(self.verdict(captured,'explanation'),'UNRESOLVED')

    def test_unresolved_excluded_target_cannot_certify_prose(self):
        self.document(wrapped=True)
        self.certificate['targets']['explanation.code']['status']='UNRESOLVED'
        captured=self.capture()
        self.assertEqual(self.verdict(captured,'explanation'),'UNRESOLVED')

    def test_outside_or_overlapping_exclusion_scopes_remain_unresolved(self):
        for mutation in ["document.body.append(document.querySelector('#code'))",
                         "document.querySelector('#code').append(document.querySelector('#closing'))"]:
            self.document(wrapped=True);self.page.evaluate(mutation)
            captured=self.capture()
            self.assertEqual(self.verdict(captured,'explanation'),'UNRESOLVED')

    def test_ambiguous_selector_and_forged_scope_certificate_never_pass(self):
        self.document(wrapped=True)
        self.page.evaluate("document.querySelector('#code').after(document.querySelector('#code').cloneNode(true))")
        self.assertEqual(self.verdict(self.capture(),'explanation'),'UNRESOLVED')
        self.document(wrapped=True);captured=self.capture()
        for field,value in [('target','another-target'),('root_candidate_id','another-root'),('excluded_targets',[])]:
            changed=copy.deepcopy(captured)
            changed['explanation']['members'][0]['semantic_platform_fonts']['scope'][field]=value
            self.assertEqual(self.verdict(changed,'explanation'),'UNRESOLVED')
        del captured['explanation']['members'][0]['semantic_platform_fonts']
        self.assertEqual(self.verdict(captured,'explanation'),'UNRESOLVED')


if __name__=='__main__':unittest.main()
