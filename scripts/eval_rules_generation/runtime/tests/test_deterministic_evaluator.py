"""Finite runtime behavior tests on synthetic packets, never tested outputs."""
from copy import deepcopy
import unittest

from scripts.eval_rules_generation.runtime.deterministic_evaluator import evaluate


PIXELS = {"absolute_px": 2, "relative_fraction": .02}


def node(identifier="n1", *, x=0, y=0, width=100, height=40, text="Hello", parent=None):
    return {"candidate_id": identifier, "parent_member_id": parent, "status": "CAPTURED", "tag": "div", "kind": "element",
            "text_normalized": text, "text_raw": text, "attributes": {}, "has_box": True,
            "runtime_visibility": {"visible": True}, "box_document": {"x": x, "y": y, "width": width, "height": height},
            "computed_style": {"fontFamily": "Arial, Helvetica, sans-serif", "fontSize": "16px", "backgroundColor": "rgb(255, 255, 255)", "color": "rgb(0, 0, 0)",
                               "backgroundImage": "none", "borderRadius": "4px", "boxShadow": "none", "outlineStyle": "none", "gap": "0px",
                               **{"border" + side + "Width": "0px" for side in ("Top", "Right", "Bottom", "Left")},
                               **{"padding" + side: "0px" for side in ("Top", "Right", "Bottom", "Left")}},
            "ancestry": [{"opacity": "1", "display": "block", "visibility": "visible"}], "control": {"value": None}}


def assertion(predicate, prop, expected, *, targets=None, states=None, **extras):
    return {"id": "A1", "predicate": predicate, "property": prop, "expected": expected,
            "targets": targets or ["target"], "states": states or ["initial"], "quantifier": "all_members", "tolerance": None, **extras}


def fixture(assertions, targets=None, judge=None):
    targets = targets or {"target": [node()]}
    members = {key: {"status": "RESOLVED", "scope_complete": True,
                     "members": [{"candidate_id": n["candidate_id"], "source_member_index": index,
                                  "selector": "#" + n["candidate_id"], "kind": "element", "parent_member_id": n.get("parent_member_id")} for index, n in enumerate(nodes)]}
               for key, nodes in targets.items()}
    condition = {"id": "C1", "mandatory": True, "assertions": assertions, "judge": judge}
    compiled = {"case_id": "fixture", "sources": {"input_sha256": "source"}, "requirements": [{"id": "SR-01", "conditions": [condition]}]}
    plan = {"case_id": "fixture", "state_templates": {}, "scenarios": {}}
    sample = {"sample_id": "s1", "state_templates": ["initial"], "snapshot": {"targets": targets, "state": {"root_font_px": 16}},
              "capture_status": "CAPTURED", "stability": {"status": "PASS"}, "asset_ids": [], "action_log": []}
    packet = {"case_id": "fixture", "subject": {"input_sha256": "source"}, "resolution": {"method": "MODEL_AUTOMATIC", "targets": members},
              "samples": [sample], "conditions": [{"evidence_id": "SR-01.C1", "sample_ids": ["s1"]}]}
    return compiled, plan, packet


class DeterministicTests(unittest.TestCase):
    def result(self, args):
        return evaluate(*args)[0]

    def test_geometry_uses_declared_tolerance(self):
        args = fixture([assertion("number_close", "rect.width_px", 100, tolerance=PIXELS)])
        self.assertEqual(self.result(args)["verdict"], "PASS")
        args[2]["samples"][0]["snapshot"]["targets"]["target"][0]["box_document"]["width"] = 110
        self.assertEqual(self.result(args)["verdict"], "FAIL")
        args[0]["requirements"][0]["conditions"][0]["assertions"][0]["tolerance"] = None
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_group_extras_and_duplicates_are_counted(self):
        args = fixture([assertion("count_equal", "complete_scoped_semantic_card_count", 8)],
                       {"target": [node(str(i)) for i in range(9)]})
        self.assertEqual(self.result(args)["verdict"], "FAIL")
        args = fixture([assertion("multiset_equal", "visible_link_texts", ["A", "B"])],
                       {"target": [node("a", text="A"), node("b", text="A")]})
        self.assertEqual(self.result(args)["verdict"], "FAIL")

    def test_reverse_visual_order_is_not_sorted_to_expected(self):
        args = fixture([assertion("visual_order", "actual_left_to_right_semantic_sequence", ["A", "B"])],
                       {"target": [node("a", x=110, text="A"), node("b", x=0, text="B")]})
        self.assertEqual(self.result(args)["verdict"], "FAIL")

    def test_wrong_text_and_order_are_independent(self):
        args = fixture([assertion("member_texts_equal", "visible_title_by_applicable_semantic_card_identity", ["A", "B"])],
                       {"target": [node("a", x=0, text="TYPO"), node("b", x=110, text="B")]})
        self.assertEqual(self.result(args)["verdict"], "FAIL")
        args[0]["requirements"][0]["conditions"][0]["assertions"] = [assertion("visual_order", "actual_left_to_right_semantic_sequence", ["A", "B"])]
        self.assertEqual(self.result(args)["verdict"], "PASS")

    def test_unknown_semantic_index_cannot_use_current_text_or_order(self):
        args = fixture([assertion("member_texts_equal", "visible_title_by_applicable_semantic_card_identity", ["Hello"])])
        args[2]["resolution"]["targets"]["target"]["members"][0].pop("source_member_index")
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_fail_and_independent_member_gap_both_survive(self):
        first, second = node("a", text="WRONG"), node("b")
        second["status"] = "UNRESOLVED"
        args = fixture([assertion("text_exact", "visible_text", "Hello")], {"target": [first, second]},
                       judge={"mode": "fallback", "property": "visible_text"})
        result = self.result(args)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["unresolved_atoms"], ["A1"])
        self.assertEqual({m["verdict"] for m in result["atoms"][0]["members"]}, {"FAIL", "UNRESOLVED"})
        self.assertFalse(result["judge_required"])

    def test_missing_state_is_not_hidden_by_fail(self):
        args = fixture([assertion("number_close", "rect.width_px", 50, states=["initial", "after"], tolerance=PIXELS)])
        result = self.result(args)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["unresolved_atoms"], ["A1"])

    def test_capture_stability_or_identity_gap_cannot_fail_model(self):
        args = fixture([assertion("number_close", "rect.width_px", 50, tolerance=PIXELS)])
        args[2]["samples"][0]["stability"]["status"] = "UNRESOLVED"
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")
        args[2]["samples"][0]["stability"]["status"] = "PASS"
        args[2]["resolution"]["targets"]["target"]["scope_complete"] = False
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_uncertified_paint_goes_to_authorized_judge(self):
        args = fixture([assertion("color_close", "paint.background_color", "#000000", tolerance={"maximum_delta_e00": 2})],
                       judge={"mode": "fallback", "property": "paint.background_color"})
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")
        self.assertTrue(self.result(args)["judge_required"])
        args[2]["samples"][0]["snapshot"]["targets"]["target"][0]["paint_validation"] = {"direct_style_reliable": True}
        self.assertEqual(self.result(args)["verdict"], "FAIL")
        self.assertFalse(self.result(args)["judge_required"])

    def test_background_color_on_image_is_not_pixel_color(self):
        args = fixture([assertion("color_close", "paint.placeholder_background_color", "#ffffff", tolerance={"maximum_delta_e00": 2})])
        subject = args[2]["samples"][0]["snapshot"]["targets"]["target"][0]
        subject["tag"] = "img"
        subject["paint_validation"] = {"direct_style_reliable": True}
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_native_disabled_options_fail_even_without_open_capture(self):
        control = node("control")
        control.update(tag="select", control={"effective_disabled": False, "options": [
            {"actual_index": 0, "text_raw": "A", "effective_disabled": True, "hidden": False},
            {"actual_index": 1, "text_raw": "B", "effective_disabled": True, "hidden": False}]})
        args = fixture([assertion("control_available", "dropdown_role_open_action_and_scoped_options", True,
                                  targets=["dropdown", "options"], states=["initial", "options_expanded"])],
                       {"dropdown": [control], "options": [node("a", text="A"), node("b", text="B")]})
        result = self.result(args)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertIn("A1", result["unresolved_atoms"])

    def test_option_text_labels_cannot_prove_selectable_control(self):
        control = node("control")
        args = fixture([assertion("control_available", "dropdown_role_open_action_and_scoped_options", True,
                                  targets=["dropdown", "options"], states=["initial", "options_expanded"])],
                       {"dropdown": [control], "options": [node("a", text="A")]})
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_actual_native_selection_and_popup_required(self):
        control = node("control")
        control.update(tag="select", control={"effective_disabled": False, "selected_index": 0,
                       "options": [{"actual_index": 0, "text_raw": "A", "effective_disabled": False, "hidden": False}]})
        args = fixture([assertion("control_available", "dropdown_role_open_action_and_scoped_options", True,
                                  targets=["dropdown", "options"], states=["options_expanded"])],
                       {"dropdown": [control], "options": [node("a", text="A")]})
        sample = args[2]["samples"][0]
        sample.update(state_templates=["options_expanded"], iteration={"actual_option_index": 0},
                      native_popup={"selected_index_confirmed": True, "pixel_signal": {"detected": True}})
        self.assertEqual(self.result(args)["verdict"], "PASS")
        sample["native_popup"]["pixel_signal"]["detected"] = False
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_declared_grid_gaps_are_geometric_not_dom_style(self):
        nodes = [node(str(i), x=(i % 2) * 120, y=(i // 2) * 60) for i in range(4)]
        args = fixture([assertion("grid_shape", "rendered_row_column_shape", {"columns": 2, "rows": 2}, tolerance=PIXELS),
                        assertion("gap_close", "horizontal_and_vertical_neighbor_gaps_px", 20, id="A2", tolerance=PIXELS)],
                       {"target": nodes})
        self.assertEqual(self.result(args)["verdict"], "PASS")
        nodes[3]["box_document"]["x"] += 10
        self.assertEqual(self.result(args)["verdict"], "FAIL")

    def test_input_and_packet_identity_mismatch_blocks_all_numeric_failures(self):
        args = fixture([assertion("number_close", "rect.width_px", 50, tolerance=PIXELS)])
        args[2]["subject"]["input_sha256"] = "different"
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_conditional_initial_width_does_not_measure_wrong_selection(self):
        args = fixture([assertion("number_close", "closed_control.rect.width_px", 50, tolerance=PIXELS)])
        args[2]["samples"][0]["state_applicability"] = {"initial": {"condition_met": False, "observed_initial_text": "B"}}
        self.assertEqual(self.result(args)["verdict"], "UNRESOLVED")

    def test_mandatory_judge_is_explicit_without_fabricated_pass(self):
        args = fixture([], judge={"mode": "mandatory", "property": "qualitative_visible_fact"})
        result = self.result(args)
        self.assertEqual(result["atoms"][0]["atom_id"], "J1")
        self.assertEqual(result["verdict"], "UNRESOLVED")
        self.assertTrue(result["judge_required"])


if __name__ == "__main__":
    unittest.main()
