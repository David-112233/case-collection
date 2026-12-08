"""Shared captured-fact primitive counterexamples; no case files or HTML."""
import sys
import unittest
from pathlib import Path
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE))
from predicates import evaluate
PIXEL = {"absolute_px": 2.0, "relative_fraction": 0.02}

class CapturedFactCounterexamples(unittest.TestCase):
    def test_reversed_observed_sequence_fails(self):
        wanted = ["Today's Deals", "Customer Service", "Gift Cards", "Registry", "Sell"]
        self.assertEqual(evaluate("sequence_equal", wanted[::-1], wanted)["verdict"], "FAIL")

    def test_extra_or_duplicate_members_fail_complete_inventory(self):
        self.assertEqual(evaluate("count_equal", 9, 8)["verdict"], "FAIL")
        self.assertEqual(evaluate("multiset_equal", ["EN", "HI", "HI"], ["EN", "HI"])["verdict"], "FAIL")

    def test_empty_group_and_unimplemented_driver_do_not_pass(self):
        self.assertEqual(evaluate("sequence_equal", [], ["EN"])["verdict"], "UNRESOLVED")
        self.assertEqual(evaluate("control_available", {"options": ["EN"], "disabled": True}, True)["verdict"], "UNRESOLVED")

    def test_tolerance_boundaries_and_actual_reference_are_used(self):
        self.assertEqual(evaluate("number_close", 62, 60, tolerance=PIXEL)["verdict"], "PASS")
        self.assertEqual(evaluate("number_close", 62.01, 60, tolerance=PIXEL)["verdict"], "FAIL")
        self.assertEqual(evaluate("rem_close", 17, 0.85, tolerance=PIXEL, context={"root_font_px": 20})["verdict"], "PASS")
        self.assertEqual(evaluate("ratio_close", 950, 0.95, tolerance=PIXEL, context={"reference_extent_px": 1000})["verdict"], "PASS")
        self.assertEqual(evaluate("ratio_close", 950, 0.95, tolerance=PIXEL)["verdict"], "UNRESOLVED")

    def test_border_absence_is_not_relaxed_by_two_pixel_tolerance(self):
        self.assertEqual(evaluate("zero_sides", [0, 0, 0, 0], 0)["verdict"], "PASS")
        self.assertEqual(evaluate("zero_sides", [1, 1, 1, 1], 0)["verdict"], "FAIL")

    def test_color_math_and_transparency_boundary(self):
        color_tol = {"maximum_delta_e00": 2}
        self.assertEqual(evaluate("color_close", "rgb(255, 255, 255)", "#ffffff", tolerance=color_tol)["verdict"], "PASS")
        self.assertEqual(evaluate("color_close", "#000000", "#ffffff", tolerance=color_tol)["verdict"], "FAIL")
        self.assertEqual(evaluate("color_close", "rgba(0, 0, 0, 0.5)", "#000000", tolerance=color_tol)["verdict"], "UNRESOLVED")
        self.assertEqual(evaluate("number_close", float("nan"), 60, tolerance=PIXEL)["verdict"], "UNRESOLVED")

    def test_short_hex_is_exactly_equivalent_to_long_hex(self):
        from colors import srgb
        for short, expanded in (("#222", "#222222"), ("#fff", "#ffffff"), ("#aB0", "#aaBB00")):
            self.assertEqual(srgb(short), srgb(expanded))
            result=evaluate("color_close", expanded, short, tolerance={"maximum_delta_e00":2})
            self.assertEqual(result["verdict"], "PASS")
            self.assertEqual(result["observed"]["delta_e00"],0)


if __name__ == "__main__":
    unittest.main()
