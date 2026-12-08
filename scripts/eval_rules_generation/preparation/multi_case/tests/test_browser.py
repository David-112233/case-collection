"""Browser regressions for observed reference identity and genuine input."""
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

from scripts.eval_rules_generation.preparation.multi_case.reference import SNAPSHOT_SCRIPT
from scripts.eval_rules_generation.preparation.multi_case.scroll_inputs import run_input, release_link_outside
from scripts.eval_rules_generation.preparation.policy import POLICY_PATH, read_json


class BrowserContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(channel=read_json(POLICY_PATH)['environment']['browser_channel'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.page = self.browser.new_page(viewport={'width':800,'height':600})

    def tearDown(self):
        self.page.close()

    def test_html_and_per_parent_references_are_real_features(self):
        self.page.set_content('<figure><picture><img alt="a"></picture></figure><figure><picture><img alt="b"></picture></figure>')
        specs = {'viewport':{'kind':'single','selector':'html'},
                 'cards':{'kind':'group','selector':'figure'},
                 'images':{'kind':'per_parent','parent_target':'cards','selector':'img'}}
        result = self.page.evaluate(SNAPSHOT_SCRIPT.read_text(encoding='utf-8'),specs)
        features = {f['ref']:f for f in result['features']}
        self.assertEqual(result['errors'],[])
        for binding in result['bindings'].values():
            self.assertTrue(all(m['ref'] in features for m in binding['members']))
        self.assertEqual(features[result['bindings']['viewport']['members'][0]['ref']]['gt_selector'],'html')
        self.assertEqual([m['parent_member_ref'] for m in result['bindings']['images']['members']],
                         [m['ref'] for m in result['bindings']['cards']['members']])

    def test_scroll_animation_not_paused_or_sought_as_document_time(self):
        self.page.set_content('''<style>@keyframes fade{from{opacity:.2}to{opacity:1}}
          #sc{height:100px;overflow:auto;scroll-timeline:--s y}#subject{height:400px;
          animation:fade auto linear;animation-timeline:--s}</style><div id=sc><div id=subject></div></div>''')
        self.page.evaluate(SNAPSHOT_SCRIPT.read_text(encoding='utf-8'),{'subject':{'kind':'single','selector':'#subject'}})
        observed = self.page.evaluate('()=>document.getAnimations().map(a=>({progress:a.timeline!==document.timeline,state:a.playState}))')
        self.assertTrue(observed)
        self.assertTrue(all(a['progress'] and a['state'] != 'paused' for a in observed))

    def test_wheel_observes_actual_movement_without_style_override(self):
        self.page.set_content('<div id=sc style="height:100px;overflow:auto"><div style="height:600px">body</div></div>')
        original = self.page.locator('#sc').get_attribute('style')
        page = self.page
        class Observer:
            certificate={'targets':{'sc':{'members':[{'selector':'#sc','candidate_id':'sc'}]}}}
            plan={'conditions':[]}
            samples=[]
            def __init__(self):self.page=page
            def action(self,*args,**kwargs):pass
        result = run_input(Observer(),{'action':'wheel','target':'sc','axis':'y','delta_fraction':.5,'sample_windows_ms':[0,150]})
        self.assertEqual(result['status'],'OBSERVED')
        self.assertGreater(result['actual_final_scroll']['top'],0)
        self.assertEqual(self.page.locator('#sc').get_attribute('style'),original)

    def test_held_link_can_leave_and_release_without_navigation(self):
        self.page.set_content('<a id=link href="#visited" style="display:block;width:200px;height:100px">link</a>')
        box=self.page.locator('#link').bounding_box()
        self.page.mouse.move(box['x']+20,box['y']+20)
        self.page.mouse.down()
        release_link_outside(self.page)
        self.page.mouse.up()
        self.assertFalse(self.page.url.endswith('#visited'))
        self.assertFalse(self.page.locator('#link').evaluate("el=>el.matches(':active')"))


if __name__=='__main__':unittest.main()
