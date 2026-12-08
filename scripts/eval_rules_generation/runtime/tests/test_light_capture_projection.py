"""Opt-in wire regressions; no browser, HTML reads, credentials or API calls."""
import copy
import unittest

from scripts.eval_rules_generation.runtime import light_judge_v1_2 as old
from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime.light_capture_projection import enrich_projection
from scripts.eval_rules_generation.runtime.light_judge_codec import decode_tasks
from scripts.eval_rules_generation.runtime.light_batching import fits


def fixture(eid="R.C1"):
    text = ("Visible content with whitespace  \n and emoji ⚙️ 👱🏽 " * 12)
    node = {"candidate_id": "n1", "kind": "element", "status": "CAPTURED", "text_raw": text,
            "computed_style": {"fontSize": "16px"},
            "pseudo": {"before": {"content": "counter(row)", "fontSize": "48px", "color": "red"},
                       "after": {"content": '"👱🏽"', "fontSize": "64px"}}}
    narrow = copy.deepcopy(node)
    narrow["pseudo"]["after"]["fontSize"] = "32px"
    q = {"evidence_id": eid, "subject": {"output_sha256": "page-sha"},
         "criterion": {"source_condition": "Exact visible glyph and smaller narrow icon"},
         "members": [{"candidate_id": "n1", "member_id": "n1", "target": "stripe", "label": text}],
         "context_members": [], "assets": [], "required_states": ["wide", "narrow"],
         "light_measurement_fields": {"style": [], "geometry": False},
         "samples": [{"sample_id": sid, "state_templates": [state], "asset_ids": [],
                      "snapshot": {"targets": {"stripe": [observed]}}}
                     for sid, state, observed in [("s1", "wide", node), ("s2", "narrow", narrow)]]}
    return {"task_id": eid, "evidence_id": eid, "request": q, "sources": []}


class CaptureProjectionTests(unittest.TestCase):
    def test_default_and_explicit_false_are_exact_old_payload(self):
        task = fixture()
        old_data, old_images = old.bundle([task])
        expected = {**old_data, "protocol": light.PROTOCOL}
        self.assertEqual(light.bundle([task]), (expected, old_images))
        self.assertEqual(light.bundle([task], {"include_capture_pseudo": False}), (expected, old_images))
        self.assertEqual(light.project_request(task["request"]), old.project_request(task["request"]))
        self.assertEqual(light.PROMPT_SHA256, "32d1191ccac1e23aee2ec96332aad4b17bf412e74947fd77ccd3f9e4ed0bf93a")

    def test_full_text_unicode_and_raw_counter_are_not_transformed(self):
        task = fixture(); original = copy.deepcopy(task)
        data, images = light.bundle([task], {"include_capture_pseudo": True})
        value = decode_tasks(data)["R.C1"]
        capture = value["states"][0]["measurements"][0]["capture"]
        self.assertEqual(capture["text_raw"], task["request"]["samples"][0]["snapshot"]["targets"]["stripe"][0]["text_raw"])
        self.assertGreater(len(capture["text_raw"]), 40)
        self.assertIn("⚙️", capture["text_raw"])
        self.assertEqual(capture["pseudo_raw_css"]["before"]["content"], "counter(row)")
        self.assertEqual(capture["pseudo_raw_css"]["after"]["content"], '"👱🏽"')
        self.assertNotIn("color", capture["pseudo_raw_css"]["before"])
        self.assertIn("not resolved rendered characters", data["capture_facts_contract"]["boundary"])
        self.assertEqual(task, original); self.assertEqual(images, [])

    def test_pseudo_font_size_remains_bound_to_actual_sample(self):
        task = fixture()
        value = light.project_request(task["request"], include_capture_pseudo=True)
        sizes = [(s["sample_id"], s["measurements"][0]["capture"]["pseudo_raw_css"]["after"]["fontSize"]) for s in value["states"]]
        self.assertEqual(sizes, [("s1", "64px"), ("s2", "32px")])
        self.assertNotIn("style", value["states"][0]["measurements"][0])

    def test_context_does_not_become_subject_and_outside_nodes_do_not_leak(self):
        task = fixture(); q = task["request"]
        q["context_members"] = [{"candidate_id": "ctx", "member_id": "ctx", "target": "context", "label": "context"}]
        for sample in q["samples"]:
            sample["snapshot"]["targets"]["context"] = [{"candidate_id": "ctx", "status": "CAPTURED", "text_raw": "context full text"}]
            sample["snapshot"]["targets"]["outside"] = [{"candidate_id": "secret", "status": "CAPTURED", "text_raw": "must not leak"}]
        value = light.project_request(q, include_capture_pseudo=True)
        self.assertEqual([m["member_id"] for m in value["members"]], ["n1"])
        self.assertEqual([m["member_id"] for m in value["context"]], ["ctx"])
        self.assertEqual({m["member"] for m in value["states"][0]["measurements"]}, {"n1", "ctx"})
        self.assertNotIn("must not leak", str(value))

    def test_missing_fields_and_failed_capture_are_not_empty_or_stale_facts(self):
        task = fixture(); node = task["request"]["samples"][0]["snapshot"]["targets"]["stripe"][0]
        node.pop("pseudo"); node.pop("text_raw")
        value = light.project_request(task["request"], include_capture_pseudo=True)
        capture = value["states"][0]["measurements"][0]["capture"]
        self.assertNotIn("text_raw", capture); self.assertNotIn("pseudo_raw_css", capture)
        node.update(status="UNRESOLVED", text_raw="stale", pseudo={"after": {"content": '"stale"'}})
        value = light.project_request(task["request"], include_capture_pseudo=True)
        self.assertEqual(value["states"][0]["measurements"][0]["capture"], {"status": "UNRESOLVED"})

    def test_duplicate_sample_member_and_bad_state_alignment_rejected(self):
        for kind in ("sample", "member", "state"):
            task = fixture(); q = task["request"]
            if kind == "sample": q["samples"][1]["sample_id"] = "s1"
            elif kind == "member": q["samples"][0]["snapshot"]["targets"]["stripe"] *= 2
            if kind == "state":
                projected = old.project_request(q); projected["states"][0]["state"] = ["wrong"]
                with self.assertRaises(ValueError): enrich_projection(projected, q)
            else:
                with self.assertRaises(ValueError): light.project_request(q, include_capture_pseudo=True)

    def test_same_sample_member_conflict_across_tasks_rejected(self):
        first = fixture("R.C1"); second = fixture("R.C2")
        second["request"]["samples"][0]["snapshot"]["targets"]["stripe"][0]["pseudo"]["after"]["content"] = '"wrong"'
        with self.assertRaises(ValueError): light.bundle([first, second], {"include_capture_pseudo": True})

    def test_identical_shared_facts_roundtrip_and_cross_subject_rejected(self):
        first, second = fixture("R.C1"), fixture("R.C2")
        data, _ = light.bundle([first, second], {"include_capture_pseudo": True})
        decoded = decode_tasks(data)
        self.assertEqual(decoded["R.C1"]["states"], decoded["R.C2"]["states"])
        second["request"]["subject"]["output_sha256"] = "another-page"
        with self.assertRaises(ValueError): light.bundle([first, second], {"include_capture_pseudo": True})
        first["request"].pop("subject")
        with self.assertRaises(ValueError): light.bundle([first], {"include_capture_pseudo": True})

    def test_opt_in_increases_real_request_estimate_and_enforces_existing_limit(self):
        task = fixture()
        cfg = {"judge_protocol": light.PROTOCOL, "max_output_tokens": 6000}
        before = light.estimate_batch([task], cfg)
        enabled = {**cfg, "include_capture_pseudo": True}
        after = light.estimate_batch([task], enabled)
        self.assertGreater(after["request_characters"], before["request_characters"])
        self.assertGreater(after["estimated_input_tokens"], before["estimated_input_tokens"])
        limit = (before["characters"] + after["characters"]) // 2
        self.assertTrue(fits([task], {**cfg, "batch_max_characters": limit}))
        self.assertFalse(fits([task], {**enabled, "batch_max_characters": limit}))

    def test_non_boolean_opt_in_and_non_page_identity_rejected(self):
        for value in (1, "true", None):
            with self.assertRaises(ValueError): light.bundle([fixture()], {"include_capture_pseudo": value})
        with self.assertRaises(ValueError):
            light.project_request(fixture()["request"], include_capture_pseudo=True, member_ids="evidence")


if __name__ == "__main__":
    unittest.main()
