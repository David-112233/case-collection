"""Pure-memory tests: reuse identity, references and honest missing evidence.

No HTML, browser, API or repository case is read/executed by these tests.
"""
import copy
import unittest

from scripts.eval_rules_generation.preparation.multi_case.incremental import (
    validate_reuse, remap_scenario, preserve_prior_gaps,
)
from scripts.eval_rules_generation.preparation.evidence_packet import link_conditions


def fixture():
    sources = {k: str(i) * 64 for i, k in enumerate(
        ["input_sha256", "manual_sha256", "gt_sha256", "policy_sha256", "compiled_sha256",
         "target_registry_sha256", "gt_reference_sha256"], 1)}
    certificate = {"contract_version": "resolved-probes/1.0", "case_id": "case-test",
                   "subject_sha256": sources["gt_sha256"], "method": "GT_DIRECT_REFERENCE",
                   "actor": "program", "candidate_ids": ["c1"], "targets": {
                       "object": {"status": "RESOLVED", "scope_complete": True,
                                  "members": [{"candidate_id": "c1", "selector": "#reference", "kind": "element"}]}}}
    environment = {"status": "PASS", "captured_at_utc": "old", "checks": {"viewport": {"observed": [1280, 900], "pass": True}}}
    states, scenarios, conditions, samples, assets, captured = {}, {}, [], [], [], []
    for i, name in enumerate(["static", "dynamic"]):
        state, sid, aid = name + ".initial", "s" + str(i), "a" + str(i)
        states[state] = {"scenario": name, "phase": "initial", "iterate": "none", "targets": ["object"]}
        scenarios[name] = {"driver": "action_sequence", "phases": ["initial"], "restore": "dispose page",
                           "steps": [{"action": "capture", "capture_states": [state]}]}
        criterion = {"source_condition": "complete original check", "mode": "mandatory"}
        atom = {"atom_id": "JUDGE", "predicate": "api_judge", "targets": ["object"], "states": [state],
                "capture_recipe": {"facts": ["raw_text", "visibility"], "images": ["viewport"]}}
        condition = {"evidence_id": "SR-0" + str(i + 1) + ".C1", "requirement_id": "SR-0" + str(i + 1),
                     "condition_id": "C1", "dimension": "static", "source_check": "complete original check",
                     "source_fields": ["functional_requirements"], "applicability": {}, "targets": ["object"],
                     "context_targets": ["object"], "required_states": [state], "judge_request_plan": criterion,
                     "atoms": [atom], "route": "api_judge", "combination": "all"}
        conditions.append(condition)
        samples.append({"sample_id": sid, "state_templates": [state], "iteration": {"step_index": 0},
                        "action_log": [{"action": "capture", "timestamp_monotonic_ms": 123.4}],
                        "snapshot": {"targets": {"object": [{"candidate_id": "c1", "raw_text": sid}]},
                                     "state": {"timestamp_performance_ms": 77}},
                        "capture_status": "CAPTURED", "asset_ids": [aid]})
        assets.append({"asset_id": aid, "sample_id": sid, "path": "assets/" + sid + ".png",
                       "sha256": "a" * 64, "kind": "viewport"})
        captured.append({"evidence_id": condition["evidence_id"], "sample_ids": [sid], "capture_status": "CAPTURED",
                         "capture_gaps": [], "sufficiency_status": "NOT_JUDGED", "verdict": None})
    plan = {"case_id": "case-test", "policy_id": "approved", "sources": sources,
            "scenarios": scenarios, "state_templates": states, "conditions": conditions,
            "resolved_target_keys": ["object"], "sampling": {"context_margin_px": 16, "sampling_gaps": []}}
    packet = {"contract_version": "independent-evidence-packet/1.0", "case_id": "case-test",
              "subject": {"case_id": "case-test", "subject_kind": "gt_diagnostic",
                          "input_sha256": sources["input_sha256"], "output_sha256": sources["gt_sha256"]},
              "plan_sha256": "f" * 64, "plan_sources": copy.deepcopy(sources), "resolution": certificate,
              "environment_check": environment, "samples": samples, "assets": assets,
              "conditions": captured, "scenario_outcomes": [{"scenario": n, "restore": "PASS"} for n in scenarios],
              "collector_status": "CAPTURE_COMPLETED", "formal_final_score": None}
    return plan, packet


class ReuseSafety(unittest.TestCase):
    def setUp(self):
        self.previous, self.packet = fixture()
        self.current = copy.deepcopy(self.previous)
        self.certificate = copy.deepcopy(self.packet["resolution"])
        self.environment = copy.deepcopy(self.packet["environment_check"])
        self.environment["captured_at_utc"] = "new"

    def validate(self, changed=("dynamic",)):
        return validate_reuse(self.current, self.previous, self.packet, changed,
                              self.certificate, self.environment, "f" * 64)

    def test_unchanged_scene_and_timestamp_change_are_reusable(self):
        self.assertEqual(self.validate()["reused_scenarios"], ["static"])

    def test_changed_unselected_scenario_is_rejected(self):
        self.current["scenarios"]["static"]["steps"].insert(0, {"action": "hover", "target": "object"})
        with self.assertRaisesRegex(ValueError, "not selected"):
            self.validate()

    def test_changed_selected_scenario_is_allowed(self):
        self.current["scenarios"]["dynamic"]["steps"].insert(0, {"action": "wait", "ms": 50})
        self.assertEqual(self.validate()["rerun_scenarios"], ["dynamic"])

    def test_changed_state_is_rejected(self):
        self.current["state_templates"]["static.initial"]["iterate"] = "all_actual_group_members"
        with self.assertRaisesRegex(ValueError, "state declarations"):
            self.validate()

    def test_removed_atom_and_header_changes_are_audited(self):
        unsafe = {"atom_id": "A1", "predicate": "text_exact", "targets": ["object"],
                  "states": ["static.initial"], "capture_recipe": {"facts": ["raw_text"], "images": ["viewport"]}}
        self.previous["conditions"][0]["atoms"].insert(0, unsafe)
        self.previous["conditions"][0]["route"] = "hybrid"
        for key in ["compiled_sha256", "target_registry_sha256", "gt_reference_sha256"]:
            self.current["sources"][key] = "e" * 64
        result = self.validate()
        self.assertEqual(len(result["source_hash_changes"]), 3)
        self.assertEqual(result["condition_route_changes"][0]["removed_atoms"], ["A1"])

    def test_new_capture_requirement_is_rejected(self):
        self.current["conditions"][0]["atoms"][0]["capture_recipe"]["facts"].append("new_necessary_fact")
        with self.assertRaisesRegex(ValueError, "new capture demand"):
            self.validate()

    def test_judge_criterion_cannot_change(self):
        self.current["conditions"][0]["judge_request_plan"]["source_condition"] = "new expectation"
        with self.assertRaisesRegex(ValueError, "judge_request_plan"):
            self.validate()

    def test_candidate_or_projection_change_is_rejected(self):
        self.certificate["targets"]["object"]["members"][0]["kind"] = "text_segment"
        with self.assertRaisesRegex(ValueError, "certificate differs"):
            self.validate()

    def test_environment_or_immutable_subject_change_is_rejected(self):
        self.environment["checks"]["viewport"]["observed"] = [390, 900]
        with self.assertRaisesRegex(ValueError, "environment"):
            self.validate()
        self.environment = copy.deepcopy(self.packet["environment_check"])
        self.current["sources"]["gt_sha256"] = "d" * 64
        with self.assertRaisesRegex(ValueError, "immutable"):
            self.validate()

    def test_model_packet_is_rejected(self):
        self.packet["subject"]["subject_kind"] = "model_output"
        with self.assertRaisesRegex(ValueError, "only GT"):
            self.validate()

    def test_raw_facts_and_history_are_unchanged_after_reference_remap(self):
        original = copy.deepcopy(self.packet)
        batch = remap_scenario(self.packet, self.previous, "static", 37, 55, "b" * 64)
        sample, asset = batch["samples"][0], batch["assets"][0]
        self.assertEqual(sample["sample_id"], "s0037")
        self.assertEqual(sample["asset_ids"], ["a00055"])
        self.assertEqual(asset["asset_id"], "a00055")
        self.assertEqual(asset["sample_id"], "s0037")
        self.assertEqual(asset["sha256"], "a" * 64)
        self.assertTrue(asset["path"].startswith("assets/reused-"))
        self.assertEqual(sample["snapshot"], original["samples"][0]["snapshot"])
        self.assertEqual(sample["action_log"], original["samples"][0]["action_log"])
        self.assertEqual(sample["capture_origin"]["original_sample_id"], "s0")
        self.assertEqual(self.packet, original)

    def test_multigeneration_origin_keeps_each_packets_id_namespace(self):
        self.packet["samples"][0]["capture_origin"] = {
            "original_sample_id": "s0", "original_asset_id": "a0",
            "prior_capture_origin": {"original_sample_id": "s-earliest"}}
        self.packet["samples"][0]["lineage"] = {"sample_id": "s0", "asset_ids": ["a0"]}
        self.packet["assets"][0]["capture_origin"] = {
            "original_asset_id": "a0", "original_sample_id": "s0"}
        self.packet["scenario_outcomes"][0]["capture_origin"] = {
            "original_sample_id": "s0", "original_asset_id": "a0"}
        original = copy.deepcopy(self.packet)
        first = remap_scenario(self.packet, self.previous, "static", 37, 55, "b" * 64)
        self.assertEqual(first["samples"][0]["lineage"], {"sample_id": "s0", "asset_ids": ["a0"]})
        self.assertEqual(first["samples"][0]["capture_origin"]["prior_capture_origin"],
                         original["samples"][0]["capture_origin"])
        self.assertEqual(first["assets"][0]["capture_origin"]["prior_capture_origin"],
                         original["assets"][0]["capture_origin"])
        self.assertEqual(first["outcome"]["capture_origin"]["prior_capture_origin"],
                         original["scenario_outcomes"][0]["capture_origin"])
        self.assertEqual(self.packet, original)

        second_packet = copy.deepcopy(self.packet)
        second_packet["samples"][0] = first["samples"][0]
        second_packet["assets"][0] = first["assets"][0]
        second_packet["scenario_outcomes"][0] = first["outcome"]
        second = remap_scenario(second_packet, self.previous, "static", 74, 110, "c" * 64)
        self.assertEqual(second["samples"][0]["capture_origin"]["original_sample_id"], "s0037")
        self.assertEqual(second["samples"][0]["capture_origin"]["prior_capture_origin"],
                         first["samples"][0]["capture_origin"])
        self.assertEqual(second["assets"][0]["capture_origin"]["original_asset_id"], "a00055")
        self.assertEqual(second["assets"][0]["capture_origin"]["prior_capture_origin"],
                         first["assets"][0]["capture_origin"])
        self.assertEqual(second["outcome"]["capture_origin"]["prior_capture_origin"],
                         first["outcome"]["capture_origin"])

    def test_gap_reference_remap_keeps_nested_lineage_ids(self):
        self.packet["conditions"][0].update(capture_status="INCOMPLETE", capture_gaps=[{
            "state_template": "static.initial", "sample_id": "s0", "reason": "PRIOR_GAP",
            "capture_origin": {"original_sample_id": "s0", "original_asset_id": "a0"},
            "lineage": {"sample_ids": ["s0"], "asset_ids": ["a0"]},
            "incremental_lineage": {"sample_id": "s0", "asset_id": "a0"}}])
        linked = link_conditions(self.previous, self.packet["samples"], self.packet["resolution"])
        result = preserve_prior_gaps(linked, self.packet, self.previous, {"static"},
                                     {"s0": "s0037"}, {"a0": "a00055"})
        gap = result[0]["capture_gaps"][0]
        self.assertEqual(gap["sample_id"], "s0037")
        self.assertEqual(gap["capture_origin"]["original_sample_id"], "s0")
        self.assertEqual(gap["lineage"], {"sample_ids": ["s0"], "asset_ids": ["a0"]})
        self.assertEqual(gap["incremental_lineage"], {"sample_id": "s0", "asset_id": "a0"})

    def test_missing_sample_does_not_get_filled(self):
        self.packet["samples"] = []
        batch = remap_scenario(self.packet, self.previous, "static", 0, 0, "b" * 64)
        self.assertEqual(batch["samples"], [])
        self.assertEqual(batch["assets"], [])
        linked = link_conditions(self.previous, batch["samples"], self.packet["resolution"])
        self.assertEqual(linked[0]["capture_status"], "INCOMPLETE")
        self.assertIsNone(linked[0]["verdict"])

    def test_missing_asset_and_cross_scene_sample_are_rejected(self):
        self.packet["assets"] = []
        with self.assertRaisesRegex(ValueError, "missing assets"):
            remap_scenario(self.packet, self.previous, "static", 0, 0, "b" * 64)
        self.previous, self.packet = fixture()
        self.packet["samples"][0]["state_templates"].append("dynamic.initial")
        with self.assertRaisesRegex(ValueError, "cross-scenario"):
            remap_scenario(self.packet, self.previous, "static", 0, 0, "b" * 64)

    def test_missing_restore_result_is_not_promoted_to_pass(self):
        self.packet["scenario_outcomes"] = []
        batch = remap_scenario(self.packet, self.previous, "static", 0, 0, "b" * 64)
        self.assertEqual(batch["outcome"]["restore"], "UNRESOLVED")

    def test_unchanged_uncertainty_survives_relink(self):
        self.packet["conditions"][0].update(capture_status="INCOMPLETE", capture_gaps=[
            {"state_template": "static.initial", "sample_id": "s0", "reason": "ACTUAL_SOURCE_GAP"}])
        linked = link_conditions(self.previous, self.packet["samples"], self.packet["resolution"])
        result = preserve_prior_gaps(linked, self.packet, self.previous, {"static"}, {"s0": "s0037"}, {})
        self.assertEqual(result[0]["capture_status"], "INCOMPLETE")
        self.assertEqual(result[0]["capture_gaps"][0]["sample_id"], "s0037")
        self.assertEqual(result[0]["capture_gaps"][0]["reason"], "ACTUAL_SOURCE_GAP")
        self.assertIsNone(result[0]["verdict"])

    def test_repaired_selected_gap_is_not_carried_as_unchanged(self):
        self.packet["conditions"][1].update(capture_status="INCOMPLETE", capture_gaps=[
            {"state_template": "dynamic.initial", "reason": "OLD_MISSING_STATE"}])
        linked = link_conditions(self.previous, self.packet["samples"], self.packet["resolution"])
        result = preserve_prior_gaps(linked, self.packet, self.previous, {"static"}, {}, {})
        self.assertEqual(result[1]["capture_status"], "CAPTURED")
        self.assertEqual(result[1]["capture_gaps"], [])


if __name__ == "__main__":
    unittest.main()
