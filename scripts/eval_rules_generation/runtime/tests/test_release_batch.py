"""Publication approval types and isolated batch failures; synthetic mocks only."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import batch, release


class ApprovalTypes(unittest.TestCase):
    def setUp(self):
        self.records = {key: {"path": name, "sha256": "test-hash"}
                        for key, name in (("validation", "validation.json"), ("approval", "approval.json"))}
        self.documents = {
            "validation.json": {"bundle_id": "TEST", "technical_status": "PASS", "gt_status": "PASS", "mandatory_unresolved": 0},
            "approval.json": {"bundle_id": "TEST", "decision_source": "user", "confirmed_by": "TEST SYNTHETIC REVIEWER",
                              "judge_reliability_accepted": True, "release_accepted": True,
                              "agreement_path": "agreement.json", "agreement_sha256": "test-hash",
                              "protocol_path": "protocol.json", "protocol_sha256": "test-hash"},
            "agreement.json": {"bundle_id": "TEST", "status": "MEASURED_NOT_ACCEPTED", "case_split_leakage": [], "metrics": [{"split": "holdout"}]},
            "protocol.json": {"status": "USER_CONFIRMED", "acceptance_thresholds": {"test_only": .8}},
        }

    def readiness(self):
        with patch.object(release, "sha", return_value="test-hash"), patch.object(release, "read", side_effect=lambda p: self.documents[Path(p).name]):
            return release.readiness("TEST", self.records)

    def test_string_false_and_other_nonbooleans_cannot_approve(self):
        for key in ("judge_reliability_accepted", "release_accepted"):
            for invalid in ("false", "true", 0, 1, None, {}, []):
                with self.subTest(key=key, value=invalid):
                    self.documents["approval.json"][key] = invalid
                    with self.assertRaisesRegex(ValueError, "JSON boolean"):
                        self.readiness()
                self.documents["approval.json"][key] = True

    def test_missing_approval_is_rejected(self):
        del self.documents["approval.json"]["release_accepted"]
        with self.assertRaisesRegex(ValueError, "JSON boolean"):
            self.readiness()

    def test_actual_false_retains_unaccepted_status(self):
        for key, check in (("judge_reliability_accepted", "judge_human_agreement"), ("release_accepted", "research_acceptance")):
            with self.subTest(key=key):
                self.documents["approval.json"][key] = False
                result = self.readiness()
                self.assertIs(result[check], False)
                self.assertFalse(all(result.values()))
                self.documents["approval.json"][key] = True

    def test_actual_true_still_requires_other_readiness_conditions(self):
        self.assertTrue(all(self.readiness().values()))
        self.documents["agreement.json"]["case_split_leakage"] = ["test-case"]
        self.assertFalse(self.readiness()["judge_human_agreement"])


class BatchIsolation(unittest.TestCase):
    @staticmethod
    def subject(case_id="TEST-CASE"):
        return {"case_id": case_id, "output_sha256": "a" * 64}

    def execute(self, jobs, subjects=None, run_effect=None):
        subjects = subjects or {"ok.json": self.subject()}

        def read(path):
            if str(path) == "jobs.json":
                return {"jobs": jobs}
            value = subjects[str(path)]
            if isinstance(value, Exception):
                raise value
            return deepcopy(value)

        with patch.object(batch, "new_directory", return_value=Path("TEST-OUTPUT")), patch.object(batch, "read", side_effect=read), \
             patch.object(batch, "write") as writes, patch.object(batch, "run", side_effect=run_effect,
                return_value={"publication_status": "COMPLETE", "formal_score": 10}) as runner:
            results = batch.evaluate_batch("jobs.json", "TEST-OUTPUT")
            return results, writes, runner

    def test_invalid_manifest_does_not_stop_later_job(self):
        jobs = [{"release": "r.json", "subject_manifest": name} for name in ("bad.json", "ok.json")]
        results, writes, runner = self.execute(jobs, {"bad.json": ValueError("invalid JSON"), "ok.json": self.subject()})
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["publication_status"], "UNRESOLVED")
        self.assertIsNone(results[0]["formal_score"])
        self.assertEqual(results[0]["error"]["stage"], "subject_manifest")
        self.assertEqual(results[1]["formal_score"], 10)
        self.assertEqual(runner.call_count, 1)
        self.assertTrue(any(Path(call.args[0]).name == "batch_job_error.json" for call in writes.call_args_list))

    def test_missing_job_fields_and_nonobject_job_are_recorded(self):
        jobs = [{"release": "r.json"}, None, {"release": "r.json", "subject_manifest": "ok.json"}]
        results, _, runner = self.execute(jobs)
        self.assertEqual([r["publication_status"] for r in results], ["UNRESOLVED", "UNRESOLVED", "COMPLETE"])
        self.assertTrue(all(r["formal_score"] is None for r in results[:2]))
        self.assertEqual(runner.call_count, 1)

    def test_unexpected_runner_failure_is_evaluator_unresolved(self):
        jobs = [{"release": "r.json", "subject_manifest": "ok.json"}] * 2
        results, _, runner = self.execute(jobs, run_effect=[OSError("TEST IO FAILURE"), {"publication_status": "COMPLETE", "formal_score": 10}])
        self.assertEqual(results[0]["error"]["stage"], "evaluate")
        self.assertEqual(results[0]["publication_status"], "UNRESOLVED")
        self.assertIsNone(results[0]["formal_score"])
        self.assertEqual(results[1]["publication_status"], "COMPLETE")
        self.assertEqual(runner.call_count, 2)

    def test_interrupt_is_not_swallowed_as_job_failure(self):
        jobs = [{"release": "r.json", "subject_manifest": "ok.json"}]
        with self.assertRaises(KeyboardInterrupt):
            self.execute(jobs, run_effect=KeyboardInterrupt)

    def test_empty_batch_saves_empty_result(self):
        results, writes, runner = self.execute([])
        self.assertEqual(results, [])
        self.assertEqual(runner.call_count, 0)
        self.assertEqual(writes.call_args.args[1]["results"], [])

    def test_case_label_is_not_interpreted_as_output_path(self):
        jobs = [{"release": "r.json", "subject_manifest": "ok.json"}]
        results, _, runner = self.execute(jobs, {"ok.json": self.subject("../../TEST")})
        self.assertTrue(Path(results[0]["out"]).is_relative_to(Path("TEST-OUTPUT")))
        self.assertNotIn("..", Path(results[0]["out"]).name)
        self.assertEqual(runner.call_count, 1)


if __name__ == "__main__":
    unittest.main()
