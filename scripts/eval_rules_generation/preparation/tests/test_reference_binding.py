"""Adversarial synthetic GT fixtures for the finite reference-binding interface.

These are not tested model outputs or matcher/calibration experiments.
"""
import sys
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))
from gt_reference import wait_stable


class ReferenceBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)
        cls.context = cls.browser.new_context(viewport={"width": 800, "height": 600}, java_script_enabled=False)
        cls.page = cls.context.new_page()
        cls.script = (MODULE / "reference_snapshot.js").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.context.close()
        cls.browser.close()
        cls.pw.stop()

    def snapshot(self, html, specs):
        self.page.set_content("<!doctype html><body>" + html)
        self.page.mouse.move(-10, -10)
        return self.page.evaluate(self.script, specs)

    def members(self, snapshot, key):
        features = {f["ref"]: f for f in snapshot["features"]}
        return [features[m["ref"]] for m in snapshot["bindings"][key]["members"]]

    def test_extra_duplicate_cards_are_retained_not_filtered(self):
        snapshot = self.snapshot("<section>" + "".join(f"<article><h2>{i % 2}</h2></article>" for i in range(9)) + "</section>", {
            "cards": {"kind": "group", "selector": "article", "expected_count": 8},
            "titles": {"kind": "per_parent", "parent_target": "cards", "selector": "h2"}})
        self.assertEqual(len(self.members(snapshot, "cards")), 9)
        self.assertEqual([f["text_raw"] for f in self.members(snapshot, "titles")], [str(i % 2) for i in range(9)])
        self.assertEqual(snapshot["errors"][0]["reason"], "GT_BINDING_COUNT_MISMATCH")

    def test_wrong_text_and_reversed_order_do_not_filter_references(self):
        snapshot = self.snapshot("<nav><a>wrong C</a><a>wrong B</a><a>wrong A</a></nav>", {
            "links": {"kind": "group", "selector": "nav > a"}})
        self.assertEqual([f["text_raw"] for f in self.members(snapshot, "links")], ["wrong C", "wrong B", "wrong A"])
        self.assertFalse(snapshot["errors"])

    def test_single_ambiguity_and_empty_group_are_unresolved(self):
        snapshot = self.snapshot("<button>A</button><button>B</button>", {
            "one": {"kind": "single", "selector": "button"},
            "missing": {"kind": "group", "selector": "article"}})
        for key in ("one", "missing"):
            self.assertEqual(snapshot["bindings"][key]["status"], "UNRESOLVED")
            self.assertFalse(snapshot["bindings"][key]["members"])

    def test_hidden_native_options_kept_and_not_confused_with_visible_text(self):
        snapshot = self.snapshot("<header><select><option>A</option><option>B</option><option>B</option></select></header>", {
            "options": {"kind": "group", "selector": "option"},
            "header": {"kind": "single", "selector": "header"}})
        options = self.members(snapshot, "options")
        self.assertEqual([f["text_raw"] for f in options], ["A", "B", "B"])
        self.assertTrue(all(f["native_option"] and not f["rendered"] for f in options))
        self.assertEqual(self.members(snapshot, "header")[0]["text_normalized"], "A")

    def test_shared_node_unicode_glyph_and_label_projections(self):
        snapshot = self.snapshot("<a>📍 India</a>", {
            "icon": {"kind": "single", "selector": "a", "segment_text": "📍"},
            "label": {"kind": "single", "selector": "a", "segment_text": "India"}})
        icon = self.members(snapshot, "icon")[0]
        label = self.members(snapshot, "label")[0]
        self.assertEqual(icon["owner_ref"], label["owner_ref"])
        self.assertEqual(icon["segment"]["end_utf16"], 2)
        self.assertEqual(label["segment"]["start_utf16"], 3)
        self.assertGreater(icon["box_document"]["width"], 0)

    def test_child_ambiguity_is_not_silently_first_matched(self):
        snapshot = self.snapshot("<article><h2>A</h2><h2>B</h2></article>", {
            "cards": {"kind": "group", "selector": "article"},
            "title": {"kind": "per_parent", "parent_target": "cards", "selector": "h2"}})
        self.assertEqual(snapshot["bindings"]["title"]["status"], "UNRESOLVED")

    def test_union_duplicate_member_is_not_silently_deduplicated(self):
        snapshot = self.snapshot("<a>A</a>", {
            "group": {"kind": "union", "parts": [{"selector": "a"}, {"selector": "a"}]}})
        self.assertEqual(snapshot["bindings"]["group"]["status"], "UNRESOLVED")

    def test_below_fold_objects_remain_bound_in_document_coordinates(self):
        snapshot = self.snapshot("<div style='height:1200px'></div><article>below</article>", {
            "card": {"kind": "single", "selector": "article"}})
        card = self.members(snapshot, "card")[0]
        self.assertTrue(card["rendered"])
        self.assertFalse(card["in_viewport"])
        self.assertGreater(card["box_document"]["y"], 600)

    def test_font_inventory_preserves_nested_text_order_and_control_projections(self):
        snapshot = self.snapshot("<p>first <b>second</b> third</p><input placeholder='prompt'><select><option>choice</option></select>", {
            "font_scope": {"kind": "inventory", "selector": "body"},
            "paragraph": {"kind": "single", "selector": "p"}})
        self.assertEqual(self.members(snapshot, "paragraph")[0]["text_normalized"], "first second third")
        self.assertTrue({"placeholder", "selected_text", "text_run"}.issubset({f["kind"] for f in self.members(snapshot, "font_scope")}))

    def test_stability_sampling_works_with_page_javascript_disabled(self):
        self.page.set_content("<body><p>static</p></body>")
        self.assertEqual(wait_stable(self.page)["equal_consecutive_samples"], 3)


if __name__ == "__main__":
    unittest.main()
