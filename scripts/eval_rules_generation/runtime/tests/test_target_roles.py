"""Explicit Judge roles preserve evidence and reject stale or incomplete contracts."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import target_roles


ROOT = Path(__file__).resolve().parents[4]
CASE = ROOT / "cases" / "case-004-T2"


class TargetRoles(unittest.TestCase):
    def setUp(self):
        self.condition = {
            "evidence_id": "R.C1", "source_check": "Frozen relationship.",
            "judge_request_plan": {"source_condition": "Frozen relationship.", "property": "membership"},
            "required_states": ["static"], "context_targets": ["items", "container", "auxiliary"],
            "atoms": [{"predicate": "api_judge", "targets": ["container", "items"], "states": ["static"]}],
        }
        self.plan = {"case_id": "synthetic", "conditions": [self.condition]}
        self.resolution = {
            "items": {"status": "RESOLVED", "members": [{"candidate_id": "i1"}, {"candidate_id": "i2"}]},
            "container": {"status": "RESOLVED", "members": [{"candidate_id": "c1"}]},
            "auxiliary": {"status": "UNRESOLVED", "members": []},
        }
        self.packet = {"resolution": {"targets": self.resolution}}
        self.handoff = {
            "criterion": self.condition["judge_request_plan"], "resolution": self.resolution,
            "samples": [{"sample_id": "s1", "snapshot": {"targets": {
                "items": [{"candidate_id": "i1", "raw_text": "complete text"}],
                "container": [{"candidate_id": "c1", "observed": "context fact"}],
            }}, "asset_ids": ["a1", "a2"]}],
            "assets": [{"asset_id": "a1", "logical_targets": ["items"]},
                       {"asset_id": "a2", "logical_targets": ["container"]}],
            "capture_gaps": [{"kind": "MISSING_OPTIONAL_VIEW", "detail": "original acquisition gap"}],
        }
        self.role = {"source_condition": "Frozen relationship.", "subject_targets": ["items"],
                     "context_targets": ["container"], "relationship": {
                         "evaluation_unit": "whole_group", "context_association": "shared_scope",
                         "description": "Declared items are judged in the container."}}
        self.config = {"partition_plan": {"case_id": "synthetic", "target_roles_by_evidence": {"R.C1": self.role}}}
        handoff_patch = patch.object(target_roles, "judge_handoff", return_value=self.handoff)
        self.mock_handoff = handoff_patch.start()
        self.addCleanup(handoff_patch.stop)

    def prepare(self, config=None):
        return target_roles.prepare_envelope(self.plan, self.packet, "R.C1", None,
                                             self.config if config is None else config)

    def test_separates_roles_without_losing_facts_images_or_gaps(self):
        before = deepcopy((self.plan, self.packet, self.handoff, self.config))
        envelope = self.prepare()
        self.assertEqual(list(envelope["resolution"]), ["items"])
        self.assertEqual(set(envelope["context_resolution"]), {"container", "auxiliary"})
        self.assertEqual(envelope["role_contract"]["required_context_targets"], ["container"])
        for key in ("samples", "assets", "capture_gaps"):
            self.assertEqual(envelope[key], self.handoff[key])
        self.assertEqual(envelope["required_states"], envelope["role_contract"]["required_states"])
        self.assertEqual(envelope["criterion"]["relationship"], self.role["relationship"])
        self.assertEqual(before, (self.plan, self.packet, self.handoff, self.config))
        envelope["samples"][0]["snapshot"]["targets"]["container"][0]["observed"] = "changed copy"
        self.assertEqual(before, (self.plan, self.packet, self.handoff, self.config))

    def test_unresolved_context_is_preserved_without_inventing_failure(self):
        self.resolution["container"] = {"status": "UNRESOLVED", "members": [], "reason": "ambiguous candidates"}
        envelope = self.prepare()
        self.assertEqual(envelope["context_resolution"]["container"], self.resolution["container"])
        self.assertNotIn("verdict", envelope)
        self.assertEqual(envelope["role_contract"]["required_context_targets"], ["container"])

    def test_portable_request_keeps_context_only_supplemental_view_without_subject_verdict(self):
        from scripts.eval_rules_generation.runtime.api_judge import portable_request
        self.handoff["samples"][0].update(supplemental_view=True)
        targets = self.handoff["samples"][0]["snapshot"]["targets"]
        targets["items"][0]["intersects_viewport"] = False
        targets["container"][0]["intersects_viewport"] = True
        self.handoff["samples"].append({
            "sample_id": "unrelated-tile", "supplemental_view": True, "asset_ids": ["a3"],
            "snapshot": {"targets": {"auxiliary": [{"candidate_id": "aux", "intersects_viewport": True}]}},
        })
        self.handoff["assets"].append({"asset_id": "a3", "logical_targets": ["auxiliary"]})
        request = portable_request(self.prepare())
        self.assertEqual([sample["sample_id"] for sample in request["samples"]], ["s1"])
        self.assertEqual({asset["asset_id"] for asset in request["assets"]}, {"a1", "a2"})
        self.assertEqual(list(request["resolution"]), ["items"])
        self.assertEqual(request["resolution"]["items"], self.resolution["items"])
        self.assertEqual(request["context_resolution"]["container"], self.resolution["container"])
        self.assertNotIn("member_results", request)
        self.assertNotIn("verdict", request)

    def test_undeclared_roles_preserve_legacy_judge_target_behavior(self):
        envelope = self.prepare(config={})
        self.assertEqual(list(envelope["resolution"]), ["container", "items"])
        self.assertNotIn("role_contract", envelope)
        self.assertNotIn("context_resolution", envelope)
        self.assertNotIn("relationship", envelope["criterion"])
        self.assertEqual(envelope["assets"], self.handoff["assets"])

    def test_stale_exact_condition_rejected(self):
        self.role["source_condition"] += " changed"
        with self.assertRaisesRegex(ValueError, "stale"):
            self.prepare()
        self.mock_handoff.assert_not_called()

    def test_unknown_uncovered_empty_duplicate_or_overlapping_roles_rejected(self):
        mutations = [(["unknown"], ["container"]), (["items"], []), ([], ["container", "items"]),
                     (["items", "items"], ["container"]), (["items"], ["items", "container"])]
        for subjects, contexts in mutations:
            with self.subTest(subjects=subjects, contexts=contexts):
                self.role["subject_targets"], self.role["context_targets"] = subjects, contexts
                with self.assertRaises(ValueError):
                    self.prepare()

    def test_unknown_evidence_or_wrong_case_rejected(self):
        self.config["partition_plan"]["target_roles_by_evidence"]["unknown"] = deepcopy(self.role)
        with self.assertRaisesRegex(ValueError, "unknown Evidence"):
            self.prepare()
        del self.config["partition_plan"]["target_roles_by_evidence"]["unknown"]
        self.config["partition_plan"]["case_id"] = "another"
        with self.assertRaisesRegex(ValueError, "another case"):
            self.prepare()

    def test_frozen_state_mismatch_rejected(self):
        self.condition["atoms"][0]["states"] = ["hovered"]
        with self.assertRaisesRegex(ValueError, "state contract"):
            self.prepare()

    def test_missing_context_or_original_judge_resolution_rejected(self):
        del self.resolution["container"]
        with self.assertRaisesRegex(ValueError, "missing from handoff"):
            self.prepare()
        self.resolution["container"] = {"members": []}
        del self.resolution["auxiliary"]
        with self.assertRaisesRegex(ValueError, "context is missing"):
            self.prepare()

    def test_no_relationship_is_inferred_from_prose(self):
        for relationship in ({}, {"evaluation_unit": "whole_group"},
                             {"evaluation_unit": "whole_group", "context_association": "shared_scope"}):
            with self.subTest(relationship=relationship):
                self.role["relationship"] = relationship
                with self.assertRaises(ValueError):
                    self.prepare()

    def test_parent_association_requires_exact_explicit_parent_but_does_not_guess_pairs(self):
        self.role["relationship"].update(evaluation_unit="per_subject", context_association="parent_member_id")
        with self.assertRaisesRegex(ValueError, "parent association"):
            self.prepare()
        self.role["relationship"]["parent_target"] = "items"
        envelope = self.prepare()
        self.assertEqual(envelope["role_contract"]["parent_target"], "items")
        self.assertNotIn("parent_member_id", envelope["context_resolution"]["container"]["members"][0])
        self.assertEqual(envelope["samples"], self.handoff["samples"])

    def test_pair_requires_two_subject_targets_and_retains_both(self):
        self.role["relationship"]["evaluation_unit"] = "paired"
        with self.assertRaisesRegex(ValueError, "exactly two"):
            self.prepare()
        self.role["subject_targets"], self.role["context_targets"] = ["items", "container"], []
        envelope = self.prepare()
        self.assertEqual(set(envelope["resolution"]), {"items", "container"})
        self.assertEqual(envelope["role_contract"]["required_context_targets"], [])
        self.assertEqual(envelope["role_contract"]["evaluation_unit"], "paired")


class CaseDeclaredRoles(unittest.TestCase):
    def test_all_explicit_case_roles_bind_exact_source_and_cover_original_targets(self):
        plan = json.loads((CASE / "evaluation_preparation" / "v1" / "acquisition_plan.json").read_text(encoding="utf8"))
        config = json.loads((CASE / "evaluation_runtime" / "judge_partition_plan.json").read_text(encoding="utf8"))
        conditions = {c["evidence_id"]: c for c in plan["conditions"]}
        table = config["target_roles_by_evidence"]
        self.assertEqual(len(table), 15)
        self.assertEqual(sum(bool(r["context_targets"]) for r in table.values()), 12)
        self.assertEqual(sum(r["relationship"]["evaluation_unit"] == "paired" for r in table.values()), 3)
        for evidence_id, role in table.items():
            with self.subTest(evidence_id=evidence_id):
                condition = conditions[evidence_id]
                atoms = [a for a in condition["atoms"] if a["predicate"] == "api_judge"]
                self.assertEqual(len(atoms), 1)
                subjects, contexts, relationship = target_roles._declaration(condition, atoms[0], role)
                self.assertEqual(set(subjects + contexts), set(atoms[0]["targets"]))
                self.assertEqual(role["source_condition"], condition["source_check"])
                self.assertEqual(relationship, role["relationship"])


if __name__ == "__main__":
    unittest.main()
