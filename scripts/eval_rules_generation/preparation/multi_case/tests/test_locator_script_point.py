"""driver.point(): opt-in position.locator_script (case-frozen JS point locator)."""
import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.preparation.multi_case import driver


class FakeLocator:
    def count(self):
        return 1

    def bounding_box(self):
        return {"x": 0, "y": 0, "width": 100, "height": 100}


class FakePage:
    def __init__(self, result):
        self.result, self.calls = result, []

    def locator(self, selector):
        return FakeLocator()

    def evaluate(self, script, arg=None):
        self.calls.append(script)
        if arg is None:
            return self.result
        return {"target_hit": True, "hit_tag": "DIV", "hit_id": "", "locator_audit": arg.get("audit")}


class Rec:
    def __init__(self, page):
        self.page = page
        self.certificate = {"targets": {"page": {"members": [{"candidate_id": "m00000", "selector": "body"}]}}}


class LocatorScriptPoint(unittest.TestCase):
    def script(self):
        directory = Path(tempfile.mkdtemp(dir=driver.ROOT / "scripts"))
        self.addCleanup(lambda: [p.unlink() for p in directory.iterdir()] and None or directory.rmdir())
        path = directory / "loc.js"
        path.write_text("() => ({x: 12, y: 34})", encoding="utf-8")
        return path.relative_to(driver.ROOT).as_posix()

    def test_point_from_script(self):
        page = FakePage({"x": 12, "y": 34, "audit": {"rule": "t"}})
        x, y, cid, hit = driver.point(Rec(page), {"target": "page", "position": {"locator_script": self.script()}})
        self.assertEqual((x, y, cid), (12, 34, "m00000"))
        self.assertEqual(hit["locator_audit"], {"rule": "t"})
        self.assertIn("({x: 12, y: 34})", page.calls[0])

    def test_no_point_is_evaluator_gap(self):
        with self.assertRaisesRegex(ValueError, "EVAL-LOCATOR-GAP"):
            driver.point(Rec(FakePage(None)), {"target": "page", "position": {"locator_script": self.script()}})

    def test_script_must_be_repository_js(self):
        with self.assertRaises(ValueError):
            driver.point(Rec(FakePage({"x": 1, "y": 1})), {"target": "page", "position": {"locator_script": "../outside.js"}})

    def test_default_position_unchanged(self):
        page = FakePage({"x": 0, "y": 0})
        page.locator = lambda s: type("L", (), {"count": lambda self: 1,
                                                "bounding_box": lambda self: {"x": 0, "y": 0, "width": 10, "height": 20},
                                                "evaluate": lambda self, js, p: {"target_hit": True}})()
        x, y, _, _ = driver.point(Rec(page), {"target": "page"})
        self.assertEqual((x, y), (5, 10))


if __name__ == "__main__":
    unittest.main()
