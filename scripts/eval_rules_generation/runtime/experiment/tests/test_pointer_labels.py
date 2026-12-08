"""Real browser regression for hidden native controls activated by labels."""
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime.experiment.pointer_area import POINT_JS


class NativeLabelTests(unittest.TestCase):
    def test_physical_label_click_and_preserved_control_geometry(self):
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page(java_script_enabled=False)
            page.set_content('<style>input{display:none}label{display:block;width:120px;height:40px;background:red}</style>'
                             '<input id="toggle" type="checkbox"><label for="toggle"><span>Open</span></label>')
            loc=page.locator('#toggle')
            hit=loc.evaluate(POINT_JS)
            self.assertTrue(hit['associated_label_hit'])
            self.assertFalse(loc.is_checked())
            page.mouse.click(hit['x'],hit['y'])
            self.assertTrue(loc.is_checked())
            snapshot=Path('scripts/eval_rules_generation/preparation/sample_snapshot.js').read_text(encoding='utf-8')
            item=page.evaluate(snapshot,{'switch':[{'selector':'#toggle','candidate_id':'control','kind':'element'}]})['targets']['switch'][0]
            self.assertEqual(item['box_viewport']['width'],0)
            self.assertTrue(item['control']['checked'])
            labels=item['control']['associated_labels']
            self.assertEqual(len(labels),1)
            self.assertEqual(labels[0]['box_viewport']['width'],120)
            self.assertEqual(labels[0]['descendants'][0]['tag'],'span')
            page.locator('label').evaluate('el=>el.style.display="none"')
            self.assertFalse(loc.evaluate(POINT_JS)['target_hit'])
            browser.close()

    def test_unassociated_label_is_not_a_target(self):
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page(java_script_enabled=False)
            page.set_content('<input id="x" hidden><label for="wrong">Visible unrelated</label>')
            self.assertFalse(page.locator('#x').evaluate(POINT_JS)['target_hit'])
            browser.close()


if __name__=='__main__':unittest.main()
