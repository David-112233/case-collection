"""Local checks for evaluation_common (0 API, synthetic pages only).

    python scripts/case_tools/evaluation_common/tests/test_evaluation_common.py
"""
import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

COMMON = Path(__file__).resolve().parents[1]
ROOT = COMMON.parents[2]
sys.path[:0] = [str(ROOT), str(COMMON)]
import judge_notes
import visible_page
from PIL import Image
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.common import sha
from scripts.eval_rules_generation.runtime.light_judge_codec import decode_tasks

VIEWPORT = {"wide": {"width": 800, "height": 600}}
BLOCK = "<div style='width:1100px;height:900px;background:#36c'></div>"
PAGES = {   # body style, extent a person can reach
    "fits": ("<div>x</div>", "margin:0", [800, 600]),
    "hidden": (BLOCK, "margin:0;overflow:hidden;height:100vh", [800, 600]),
    "scrolls": (BLOCK, "margin:0", [1100, 900]),
    "hidden_x_only": (BLOCK, "margin:0;overflow-x:hidden", [800, 900]),
    "smooth": ("<style>html{scroll-behavior:smooth}</style>" + BLOCK, "margin:0", [1100, 900]),
}


class Common(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(tempfile.mkdtemp(prefix="evaluation_common_"))
        cls.html = {}
        for name, (content, style, _) in PAGES.items():
            cls.html[name] = cls.folder / (name + ".html")
            cls.html[name].write_text(f"<!DOCTYPE html><body style='{style}'>{content}</body>", encoding="utf-8")
        with ThreadPoolExecutor(3) as pool:
            cls.extent = dict(zip(PAGES, pool.map(lambda n: visible_page.extents(cls.html[n], VIEWPORT), PAGES)))

    def request(self, size, state="wide"):
        path = self.folder / f"doc-{size[0]}x{size[1]}.png"
        Image.new("RGB", size, "#123456").save(path)
        return {"assets": [{"asset_id": "a1", "kind": "document_context", "sample_id": "s0", "path": path.name,
                            "absolute_path": str(path), "sha256": sha(path)}],
                "samples": [{"sample_id": "s0", "state_templates": [state], "asset_ids": ["a1"]}]}

    def config(self):
        return {"visible_page": {"state_viewports": VIEWPORT}, "light_asset_directory": str(self.folder / "crops")}

    def test_reachable_size(self):
        for name, (_, _, expected) in PAGES.items():
            got = self.extent[name]["wide"]
            for a, b in zip(got, expected):      # a classic scrollbar may add its own width
                self.assertLessEqual(abs(a - b), 16, (name, got))

    def test_cut_only_hidden_overflow(self):
        for name, size, status, expected in (("hidden", (1100, 900), "HIDDEN_OVERFLOW_CUT", (800, 600)),
                                             ("fits", (800, 600), "AS_CAPTURED", None),
                                             ("fits", (801, 602), "AS_CAPTURED", None)):
            request = self.request(size)
            assets = visible_page.cut_hidden_overflow(request, self.folder, self.config(), self.html[name])
            self.assertEqual(request["samples"][0]["page_image"], status)
            self.assertEqual([a["asset_id"] for a in assets], request["samples"][0]["asset_ids"])
            if expected:
                with Image.open(assets[0]["absolute_path"]) as image:
                    self.assertEqual(image.size, expected)

    def test_off_and_undeclared_state(self):
        request = self.request((1100, 900))
        self.assertEqual(visible_page.cut_hidden_overflow(request, self.folder, {}, self.html["hidden"])[0]["asset_id"], "a1")
        with self.assertRaises(ValueError):
            visible_page.cut_hidden_overflow(self.request((1100, 900), "other"), self.folder, self.config(), self.html["hidden"])

    def test_failed_probe_keeps_the_image(self):
        broken = self.folder / "broken.html"
        broken.write_text("x", encoding="utf-8")
        visible_page._EXTENTS[(sha(broken), json.dumps(VIEWPORT, sort_keys=True))] = None
        request = self.request((1100, 900))
        visible_page.cut_hidden_overflow(request, self.folder, self.config(), broken)
        self.assertEqual((request["samples"][0]["page_image"], request["samples"][0]["asset_ids"]), ("PROBE_FAILED", ["a1"]))

    RULES = {"static_requirements": [{"id": "SR-01", "mandatory_evidence": [
        {"id": "C1", "check": "甲。"}, {"id": "C2", "check": "乙。", "note": "看不清的不因此判不满足。"},
        {"id": "C3", "check": "丙。", "note": "本条不判。"}]}], "dynamic_requirements": []}

    def test_note_reaches_the_text_really_sent(self):
        """Checks bundle() and project_request(), the text sent to the Judge, not only the stored request."""
        stub = lambda plan, packet, eid, directory, config: {
            "criterion": {"source_condition": plan[eid], "judge_scope": "not sent"}, "samples": [], "assets": []}
        saved = light.prepare_envelope
        plan = {"SR-01.C1": "甲。", "SR-01.C2": "乙。", "SR-01.C3": "丙。"}

        def sent():
            tasks = [{"task_id": eid, "request": {**light.prepare_envelope(plan, {}, eid, None, {}), "members": [],
                                                  "light_measurement_fields": {"style": [], "geometry": False}},
                      "sources": []} for eid in plan]
            projected = decode_tasks(light.bundle(tasks, {})[0])
            for task in tasks:
                self.assertEqual(light.project_request(task["request"])["condition"], projected[task["task_id"]]["condition"])
            return {eid: json.dumps(value, ensure_ascii=False, sort_keys=True) for eid, value in projected.items()}
        try:
            light.prepare_envelope = stub
            before = sent()
            self.assertEqual(judge_notes.install({}), 0)
            self.assertEqual(sent(), before)
            config = {"condition_notes": judge_notes.condition_notes(self.RULES)}
            for _ in range(2):      # installing twice must not add the note twice
                self.assertEqual(judge_notes.install(config), 2)
            after = sent()
        finally:
            light.prepare_envelope = saved
        self.assertEqual(after["SR-01.C1"], before["SR-01.C1"])
        self.assertIn('"乙。 备注：看不清的不因此判不满足。"', after["SR-01.C2"])
        self.assertIn("丙。 备注：本条不判。" + judge_notes.NOT_JUDGED, after["SR-01.C3"])
        self.assertNotIn("not sent", "".join(after.values()))

    def test_extra_notes(self):
        self.assertEqual(judge_notes.condition_notes(self.RULES, {"SR-01.C1": "丁。"})["SR-01.C1"], " 备注：丁。")
        with self.assertRaises(ValueError):
            judge_notes.condition_notes(self.RULES, {"SR-09.C1": "丁。"})


if __name__ == "__main__":
    unittest.main()
