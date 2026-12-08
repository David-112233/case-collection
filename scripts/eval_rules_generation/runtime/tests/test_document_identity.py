"""Synthetic browser identity/background regressions; mocked identity API only."""
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime import target_resolver as resolver
from scripts.eval_rules_generation.runtime.evidence_collector import ENRICH
from scripts.eval_rules_generation.runtime.light_capture_projection import _capture
from scripts.eval_rules_generation.runtime.supplemental_facts import validate_visual_order,visual_identity_gaps
from scripts.eval_rules_generation.runtime.experiment.resolve_api import fallback


class DocumentIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw=sync_playwright().start();cls.browser=cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pw.stop()

    def setUp(self):
        self.context=self.browser.new_context(viewport={'width':800,'height':600})
        self.addCleanup(self.context.close);self.page=self.context.new_page()

    def inventory(self):
        return self.page.evaluate((resolver.HERE/'candidate_snapshot.js').read_text(encoding='utf8'))

    def document_binding(self):
        inventory=self.inventory();body=next(c for c in inventory['candidates'] if c.get('tag')=='body' and c['kind']=='element')
        # Two near-identical GT root features exercise the old html/body
        # competition. The subject inventory deliberately keeps stable IDs.
        reference={'case_id':'test','features':[{**body,'ref':'html-ref'},{**body,'ref':'body-ref'}]}
        registry={'case_id':'test','targets':{'page':{'gt_binding':{'members':[{'ref':'body-ref'}]}}}}
        config={'case_id':'test','targets':{'page':{'mode':'document_surface'}}}
        certificate=resolver.resolve_inventory(inventory,registry,reference,{'output_sha256':'test'},config)
        self.assertEqual(certificate['targets']['page']['members'][0]['candidate_id'],body['candidate_id'])
        self.assertEqual(certificate['targets']['page']['members'][0]['selector'],'html > body:nth-of-type(1)')
        return certificate

    def layers(self,certificate):
        member=certificate['targets']['page']['members'][0]
        return self.page.evaluate(ENRICH,{'page':[{**member,'document_surface':True}],
                                         'header':[{'candidate_id':'header','selector':'header'}]})

    def test_semantic_body_binding_never_chooses_matching_colored_header(self):
        self.page.set_content('<style>body{background:yellow}header{background:#1e1e1e}</style><header>Heading and explanation</header><main>Items</main>')
        certificate=self.document_binding();facts=self.layers(certificate)
        self.assertNotIn('document_surface',facts['page'][0])  # simple opaque body needs no extra payload
        self.assertNotIn('document_surface',facts['header'][0])

    def test_transparent_body_reports_html_paint_without_claiming_absent_background(self):
        self.page.set_content('<style>html{background:rgb(30,30,30)}body{background:transparent}</style><header>Heading</header><main>Items</main>')
        facts=self.layers(self.document_binding());surface=facts['page'][0]['document_surface']
        self.assertEqual(surface['html']['background_color'],'rgb(30, 30, 30)')
        self.assertEqual(surface['body']['background_color'],'rgba(0, 0, 0, 0)')
        pixel=Image.open(io.BytesIO(self.page.screenshot())).convert('RGB').getpixel((0,0))
        self.assertEqual(pixel,(30,30,30))
        projected=_capture({'status':'CAPTURED','document_surface':surface})
        self.assertEqual(projected['document_surface'],surface)
        self.assertIn('not evidence of an absent',surface['boundary'])
        self.assertNotIn('document_surface',facts['header'][0])

    def test_different_html_and_body_layers_are_both_retained(self):
        self.page.set_content('<style>html{background:red}body{background:#1e1e1e;margin:20px;width:100px;height:100px}</style><header>Heading</header>')
        surface=self.layers(self.document_binding())['page'][0]['document_surface']
        self.assertEqual(surface['html']['background_color'],'rgb(255, 0, 0)')
        self.assertEqual(surface['body']['background_color'],'rgb(30, 30, 30)')
        pixel=Image.open(io.BytesIO(self.page.screenshot())).convert('RGB').getpixel((0,0))
        self.assertEqual(pixel,(255,0,0))

    def test_incorrect_document_projection_is_not_certified(self):
        self.page.set_content('<header>Not a page root</header>')
        row=self.page.evaluate(ENRICH,{'page':[{'candidate_id':'wrong','selector':'header','document_surface':True}]})['page'][0]
        self.assertFalse(row['document_surface_binding_valid']);self.assertEqual(row['status'],'UNRESOLVED')

    def test_mock_api_fallback_keeps_visual_declaration_and_rechecks_narrow_state(self):
        self.page.set_content('<style>main{display:flex;flex-direction:column}p{height:30px;margin:0}@media(max-width:500px){main{flex-direction:column-reverse}}</style><header>Unrelated</header><main><p>A</p><p>B</p></main>')
        inventory=self.inventory();members=[c for c in inventory['candidates'] if c.get('tag')=='p' and c['kind']=='element']
        group_ids=[c['candidate_id'] for c in members]
        registry={'targets':{key:{'description':key,'cardinality':cardinality,'model_identity_plan':{}}
                             for key,cardinality in [('items','group'),('first','single')]}}
        certificate={'case_id':'test','subject_sha256':'test','inventory':inventory,'targets':{
            'items':{'status':'UNRESOLVED','scope_complete':False,'members':[],'method':'children'},
            'first':{'status':'UNRESOLVED','scope_complete':False,'members':[],'method':'visual_member',
                     'identity_mode':'visual_member','visual_order_scope':'items','visual_order_group':[],
                     'visual_order_axis':'top','visual_order_index':0,'visual_order_tolerance_px':1}}}
        configuration={'accepted_response_models':['mock'],'max_attempts':1,'identity_resolver_config':{'targets':{
            'items':{'mode':'children'},'first':{'mode':'visual_member','scope':'items','index':1}}}}
        def call(*args):
            return {'content':json.dumps({'targets':{
                'items':{'status':'RESOLVED','scope_complete':True,'candidate_ids':group_ids,'reason':'Complete actual group'},
                'first':{'status':'RESOLVED','scope_complete':True,'candidate_ids':[group_ids[0]],'reason':'First visual member'}}}),
                    'model':'mock','usage':{},'request_id':'mock-only','finish_reason':'stop'}
        with tempfile.TemporaryDirectory() as directory:
            fixed=fallback(self.page,certificate,registry,configuration,Path(directory)/'mock_identity',call=call)
        self.assertEqual(fixed['targets']['first']['method'],'API_IDENTITY_PROGRAM_VALIDATED')
        self.assertEqual(len(fixed['targets']['first']['visual_order_group']),2)
        self.assertEqual(validate_visual_order(self.page,fixed)['first']['status'],'PASS')
        fixed['targets']['child']={'status':'RESOLVED','members':[],'identity_dependencies':['first']}
        fixed['targets']['heading']={'status':'RESOLVED','members':[],'identity_dependencies':[]}
        self.page.set_viewport_size({'width':375,'height':600})
        checked=validate_visual_order(self.page,fixed)
        self.assertEqual(checked['first']['status'],'UNRESOLVED')
        gaps=visual_identity_gaps(fixed,checked)
        self.assertIn('child',gaps);self.assertNotIn('heading',gaps)
        fixed['targets']['items']['status']='UNRESOLVED'
        self.assertEqual(resolver.enforce_identity_declarations(fixed)['targets']['first']['status'],'UNRESOLVED')


if __name__=='__main__':unittest.main()
