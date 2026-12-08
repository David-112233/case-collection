import json
import copy
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright
from scripts.eval_rules_generation.runtime.target_resolver import resolve, hungarian, text_similarity, resolve_inventory
from scripts.eval_rules_generation.preparation.evidence_packet import validate_resolution

ROOT=Path(__file__).resolve().parents[4]
CASE=ROOT/'cases/case-004-T2'


class ResolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw=sync_playwright().start();cls.browser=cls.pw.chromium.launch()
        cls.context=cls.browser.new_context(viewport={'width':1280,'height':900},java_script_enabled=False)
        prep=CASE/'evaluation_preparation/v1'
        cls.registry=json.loads((prep/'target_registry.json').read_text('utf-8'))
        cls.reference=json.loads((prep/'gt_reference.json').read_text('utf-8'))
        cls.plan=json.loads((prep/'acquisition_plan.json').read_text('utf-8'))
        cls.config=json.loads((CASE/'evaluation_runtime/resolver_config.json').read_text('utf-8'))
        cls.html=(CASE/'ground_truth.html').read_text('utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.context.close();cls.browser.close();cls.pw.stop()

    def capture(self,mutation=None):
        page=self.context.new_page();self.addCleanup(page.close)
        page.set_content(self.html);page.evaluate('document.fonts.ready')
        if mutation:page.evaluate(mutation)
        return page,resolve(page,self.registry,self.reference,{'output_sha256':'synthetic-fixture','subject_kind':'synthetic'},self.config)

    def test_hungarian_global_not_greedy(self):
        self.assertEqual(hungarian([[.1,.2],[.11,.9]]),[1,0])
        self.assertEqual(text_similarity('aa','a'),2/3)

    def test_gt_auto_resolution_and_contract(self):
        _,cert=self.capture()
        unresolved={k:v['reason'] for k,v in cert['targets'].items() if v['status']!='RESOLVED'}
        self.assertEqual(unresolved,{})
        validate_resolution(self.plan,cert,{'output_sha256':'synthetic-fixture'})
        self.assertEqual(len(cert['targets']['cards']['members']),8)
        self.assertEqual(len(cert['targets']['search.category.options']['members']),8)

    def test_reversed_links_preserve_actual_order(self):
        page,cert=self.capture("() => {const p=document.querySelector('.panel-links');[...p.children].reverse().forEach(c=>p.append(c));}")
        links=cert['targets']['secondary.links']
        self.assertEqual(links['status'],'RESOLVED')
        observed=[page.locator(p['selector']).inner_text() for p in links['members']]
        self.assertEqual(observed,['Sell','Registry','Gift Cards','Customer Service',"Today's Deals"])

    def test_ninth_card_wrong_title_not_filtered(self):
        _,cert=self.capture("() => {const p=document.querySelector('.shop-section'),c=p.children[0].cloneNode(true);c.querySelector('h2').textContent='Unexpected extra';p.append(c);}")
        self.assertEqual(len(cert['targets']['cards']['members']),9)
        self.assertEqual(len(cert['targets']['cards.title']['members']),9)

    def test_subject_classes_never_used(self):
        _,cert=self.capture("() => {let i=0;for(const e of document.querySelectorAll('*')){if(e.className&&typeof e.className==='string'){e.style.cssText+=getComputedStyle(e).cssText;e.setAttribute('data-old-class',e.className);}} for(const sheet of document.styleSheets){for(const r of sheet.cssRules){if(r.selectorText)for(const e of document.querySelectorAll(r.selectorText)){if(!r.selectorText.includes(':'))e.style.cssText+=r.style.cssText;}}}for(const e of document.querySelectorAll('[class]'))e.className='renamed-'+i++;}")
        self.assertEqual(cert['targets']['cards']['status'],'RESOLVED')
        self.assertEqual(len(cert['targets']['cards']['members']),8)
        self.assertTrue(all('renamed-' not in m['selector'] for t in cert['targets'].values() for m in t['members']))

    def test_disabled_options_preserved(self):
        page,cert=self.capture("() => {document.querySelectorAll('option').forEach(o=>o.disabled=true);}")
        self.assertEqual(len(cert['targets']['search.category.options']['members']),8)
        self.assertTrue(all(page.locator(p['selector']).evaluate('(e)=>e.disabled') for p in cert['targets']['search.category.options']['members']))

    def test_empty_css_placeholder_and_wrapper_supported(self):
        _,cert=self.capture("() => {for(const img of document.querySelectorAll('.shop-section img')){const p=document.createElement('div');const r=img.getBoundingClientRect();Object.assign(p.style,{width:r.width+'px',height:r.height+'px',background:'#ccc'});img.replaceWith(p);}const shop=document.querySelector('.shop-section'),wrapper=document.createElement('div');wrapper.style.display='contents';while(shop.firstChild)wrapper.append(shop.firstChild);shop.append(wrapper);}")
        self.assertEqual(len(cert['targets']['cards.image']['members']),8)
        self.assertEqual(cert['targets']['cards.image']['status'],'RESOLVED')

    def test_card_identity_does_not_follow_actual_position(self):
        _,cert=self.capture("() => {const p=document.querySelector('.shop-section');[...p.children].reverse().forEach(c=>p.append(c));}")
        cards=cert['targets']['cards']['members']
        self.assertEqual([p.get('source_member_index') for p in cards],list(reversed(range(8))))
        self.assertEqual([p.get('source_member_index') for p in cert['targets']['cards.title']['members']],list(reversed(range(8))))

    def test_empty_page_does_not_certify_absence(self):
        page=self.context.new_page();self.addCleanup(page.close);page.set_content('<html><body></body></html>')
        cert=resolve(page,self.registry,self.reference,{'output_sha256':'empty'},self.config)
        self.assertTrue(all(t['status']=='UNRESOLVED' for t in cert['targets'].values()))
        self.assertFalse(any(t.get('absence_certified') for t in cert['targets'].values()))

    def test_unknown_shop_child_retained_but_not_certified_as_card(self):
        _,cert=self.capture("() => {const extra=document.createElement('div');extra.textContent='Unrelated notice';document.querySelector('.shop-section').append(extra);}")
        self.assertEqual(len(cert['targets']['cards']['members']),9)
        self.assertEqual(cert['targets']['cards']['status'],'UNRESOLVED')
        self.assertFalse(cert['targets']['cards']['scope_complete'])

    def test_duplicate_exact_identity_is_unresolved(self):
        _,cert=self.capture("() => {const c=document.querySelector('.nav-cart'),r=c.getBoundingClientRect(),copy=c.cloneNode(true);Object.assign(copy.style,{position:'absolute',left:r.x+'px',top:r.y+'px',width:r.width+'px',height:r.height+'px'});c.parentElement.append(copy);}")
        self.assertEqual(cert['targets']['cart']['status'],'UNRESOLVED')
        self.assertEqual(cert['targets']['cart']['reason'],'AMBIGUOUS_IDENTITY')

    def test_visual_member_uses_css_order_and_exports_recapture_scope(self):
        page,_=self.capture()
        registry,config=copy.deepcopy(self.registry),copy.deepcopy(self.config)
        registry['targets']['visual.first']={**registry['targets']['cards'],'cardinality':'single'}
        config['targets']['visual.first']={'mode':'visual_member','scope':'cards','index':1}
        unresolved=resolve(page,registry,self.reference,{'output_sha256':'synthetic-fixture'},config)
        self.assertEqual(unresolved['targets']['visual.first']['reason'],'VISUAL_ORDER_AMBIGUOUS')
        page.evaluate("() => {let p=document.querySelector('.shop-section');p.style.display='flex';p.style.flexWrap='nowrap';p.style.flexDirection='column';p.style.alignItems='flex-start';[...p.children].forEach((c,i)=>c.style.order=String(8-i));}")
        result=resolve(page,registry,self.reference,{'output_sha256':'synthetic-fixture'},config)
        target=result['targets']['visual.first']
        self.assertEqual(target['status'],'RESOLVED',target)
        self.assertEqual(target['members'][0]['candidate_id'],result['targets']['cards']['members'][-1]['candidate_id'])
        self.assertEqual(len(target['visual_order_group']),8)
        self.assertEqual(target['visual_order_index'],0)
        self.assertEqual(target['visual_order_axis'],'top')


if __name__=='__main__':unittest.main()
