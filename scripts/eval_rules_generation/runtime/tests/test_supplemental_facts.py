"""Synthetic local-browser tests, never model output or API calls."""
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime import supplemental_facts as facts


class SupplementalFactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.probe = {'candidate_id': 'x1', 'selector': '#text', 'kind': 'element'}

    def test_real_font_and_exact_text_facts_remain_conservative(self):
        self.page.set_content('<p id="text" style="font-family:Arial">AbC   exact</p>')
        self.page.screenshot()
        observation = facts.capture_member(self.page, self.probe)
        self.assertEqual(observation['platform_fonts']['status'], 'CAPTURED')
        self.assertTrue(observation['platform_fonts']['actual_glyphs_observed'])
        self.assertTrue(facts.compare_text(observation, 'AbC exact')['exact_character_sequence_after_whitespace_folding'])
        self.assertFalse(facts.compare_text(observation, 'abc exact')['exact_character_sequence_after_whitespace_folding'])
        self.assertEqual(facts.compare_text(observation, 'AbC exact')['verdict'], 'UNRESOLVED')

    def test_missing_family_uses_actual_fallback(self):
        self.page.set_content('<p id="text" style="font-family:DefinitelyMissingFont,Arial">Text</p>')
        self.page.screenshot()
        observed = facts.capture_member(self.page, self.probe)
        result = facts.font_fact(observed, 'DefinitelyMissingFont')
        self.assertFalse(result['all_observed_fonts_match_family'])
        self.assertEqual(result['verdict'], 'UNRESOLVED')

    def test_direct_text_platform_fonts_exclude_nested_font_without_dom_mutation(self):
        self.page.set_content('<aside id="text" style="font-family:Arial">Direct sentence.<code style="font-family:Consolas">Nested code</code> Ending.</aside>')
        self.page.screenshot()
        before=self.page.content()
        observed=facts.capture_member(self.page,self.probe)
        direct=observed['direct_platform_fonts']
        self.assertEqual(direct['status'],'CAPTURED',direct)
        self.assertEqual({f['familyName'] for f in direct['fonts']},{'Arial'})
        self.assertEqual([n['text'] for n in direct['nodes']],['Direct sentence.',' Ending.'])
        self.assertEqual({f['familyName'] for f in observed['platform_fonts']['fonts']},{'Arial','Consolas'})
        self.assertEqual(self.page.content(),before)

    def test_text_run_platform_fonts_cover_exact_original_node(self):
        self.page.set_content('<div id="text" style="font-family:Arial">Original<code style="font-family:Consolas">Nested</code></div>')
        self.page.screenshot()
        observed=facts.capture_member(self.page,{**self.probe,'kind':'text_run','text_node_index':0})
        self.assertEqual(observed['platform_fonts']['status'],'CAPTURED')
        self.assertEqual(observed['platform_fonts']['nodes'][0]['text'],'Original')
        self.assertEqual({f['familyName'] for f in observed['platform_fonts']['fonts']},{'Arial'})

    def test_nonunique_projection_is_unresolved(self):
        self.page.set_content('<p class="x">one</p><p class="x">two</p>')
        observed = facts.capture_member(self.page, {**self.probe, 'selector': '.x'})
        self.assertEqual(observed['text']['status'], 'UNRESOLVED')

    def test_unverified_target_does_not_capture(self):
        certificate = {'targets': {'title': {'status': 'UNRESOLVED', 'members': [self.probe]}}}
        result = facts.capture(self.page, certificate, ['title'], {'enabled': True})
        self.assertEqual(result['title']['status'], 'UNRESOLVED')

    def link(self, target='_blank', onclick=''):
        (self.root / 'destination.html').write_text('<p>Destination</p>', encoding='utf-8')
        source = self.root / 'source.html'
        source.write_text(f'<a id="text" href="destination.html" target="{target}" onclick="{onclick}">Go</a>', encoding='utf-8')
        self.page.goto(source.as_uri())

    def test_real_click_opens_new_tab(self):
        self.link()
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=1500)
        self.assertEqual(result['verdict'], 'PASS', result)
        self.assertTrue(result['opener_matches'])
        self.assertEqual(result['expected_destination'], (self.root / 'destination.html').as_uri())
        self.assertTrue(result['chromium_created_targets'])

    def test_blank_declaration_but_prevent_default_stays_unresolved(self):
        self.link(onclick='event.preventDefault()')
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=300)
        self.assertEqual(result['verdict'], 'UNRESOLVED')

    def test_same_tab_never_passes_new_tab(self):
        self.link(target='_self')
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=300)
        self.assertEqual(result['verdict'], 'UNRESOLVED')

    def test_js_link_without_href_still_proves_new_context(self):
        self.link()
        self.page.locator('#text').evaluate("e=>{e.removeAttribute('href');e.onclick=()=>window.open('destination.html','_blank')}")
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=1500)
        self.assertEqual(result['verdict'], 'PASS', result)
        self.assertIsNone(result['expected_destination'])

    def test_direct_text_excludes_nested_code(self):
        self.page.set_content('<p id="text">Direct <code>Nested</code> ending</p>')
        observed = facts.capture_member(self.page, self.probe)['text']
        self.assertEqual(observed['direct_text'], 'Direct  ending')
        self.assertEqual(observed['child_element_text'], ['Nested'])

    def test_new_tab_is_proven_when_destination_network_fails(self):
        self.context.route('https://unreachable.invalid/**', lambda route: route.abort('failed'))
        self.page.set_content('<a id="text" href="https://unreachable.invalid/page" target="_blank">Open</a>')
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=500)
        self.assertEqual(result['verdict'], 'PASS', result)
        self.assertTrue(result['chromium_created_targets'])
        self.assertTrue(result['navigation_requests'])

    def test_new_tab_is_proven_without_destination_response(self):
        # Hold the request indefinitely. A response/DOMContentLoaded dependency
        # would time out; a real new browsing context must still be observed.
        held = []
        self.context.route('https://unreachable.invalid/**', lambda route: held.append(route))
        self.page.set_content('<a id="text" href="https://unreachable.invalid/slow" target="_blank">Open</a>')
        result = facts.click_new_tab(self.page, self.probe, timeout_ms=500)
        for route in held:
            try:
                route.abort('failed')
            except Exception:
                pass
        self.context.unroute_all(behavior='ignoreErrors')
        self.assertEqual(result['verdict'], 'PASS', result)
        self.assertTrue(result['chromium_created_targets'])

    def test_state_visual_order_checked_after_css_reorder(self):
        self.page.set_content('<style>main{display:flex;flex-direction:column}p{height:30px;margin:0}</style>'
                              '<main><p id="a">A</p><p id="b">B</p></main>')
        group = [{'candidate_id': 'a', 'selector': '#a'}, {'candidate_id': 'b', 'selector': '#b'}]
        certificate = {'targets': {'first': {'status': 'RESOLVED', 'method': 'visual_member',
            'visual_order_group': group, 'visual_order_index': 0, 'members': [group[0]]}}}
        self.assertEqual(facts.validate_visual_order(self.page, certificate)['first']['status'], 'PASS')
        self.page.add_style_tag(content='main{flex-direction:column-reverse}')
        self.assertEqual(facts.validate_visual_order(self.page, certificate)['first']['status'], 'UNRESOLVED')

    def test_hidden_visual_member_cannot_keep_identity(self):
        self.page.set_content('<p id="a">A</p><p id="b" style="display:none">B</p>')
        group = [{'candidate_id': 'a', 'selector': '#a'}, {'candidate_id': 'b', 'selector': '#b'}]
        certificate = {'targets': {'first': {'status': 'RESOLVED', 'method': 'visual_member',
            'visual_order_group': group, 'visual_order_index': 0, 'members': [group[0]]}}}
        self.assertEqual(facts.validate_visual_order(self.page, certificate)['first']['status'], 'UNRESOLVED')


if __name__ == '__main__':
    unittest.main()
