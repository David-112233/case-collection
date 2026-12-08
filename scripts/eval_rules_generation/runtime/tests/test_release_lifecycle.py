"""Identical-bundle publication updates preserve the original rules-freeze time."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.eval_rules_generation.runtime import release
from scripts.eval_rules_generation.runtime.evaluate import subject_identity
from scripts.eval_rules_generation.runtime.common import read, write, sha


class ReleaseLifecycle(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.case = self.root / "cases" / "synthetic"
        self.preparation = self.case / "preparation"
        self.runtime = self.case / "runtime"
        self.preparation.mkdir(parents=True)
        self.runtime.mkdir()
        write(self.case / "input.json", {"case_id": "synthetic"})
        self.code = self.root / "synthetic_executor.py"
        self.code.write_text("# TEST ONLY executor version one\n", encoding="utf8")
        self.plan = {"case_id": "synthetic"}
        write(self.preparation / "acquisition_plan.json", self.plan)
        self.first_path = self.root / "releases" / "candidate.json"
        self.second_path = self.root / "releases" / "validated.json"
        self.original_time = "2026-09-01T00:00:00+00:00"
        self.issue_time = "2026-09-03T00:00:00+00:00"
        for patcher in (
            patch.object(release, "ROOT", self.root),
            patch.object(release, "compile_plan", return_value=self.plan),
            patch.object(release, "version", return_value="TEST-1.0"),
            patch.object(release, "bundle_files", side_effect=self.bundle_files),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        with patch.object(release, "now", return_value=self.original_time):
            self.first = release.freeze(self.case, self.preparation, self.runtime, self.first_path)

    def bundle_files(self, case, preparation, runtime):
        return {str(path.relative_to(self.root).as_posix()): sha(path)
                for path in (case / "input.json", self.code)}

    def next_release(self, *, previous=True, validation=None):
        with patch.object(release, "now", return_value=self.issue_time):
            return release.freeze(self.case, self.preparation, self.runtime, self.second_path,
                                  validation=validation, previous_release=self.first_path if previous else None)

    def synthetic_manifest(self, bundle_id, generated_at="2026-09-02T00:00:00+00:00"):
        # Test-only source is authored here, never borrowed from model outputs.
        output = self.case / "synthetic_test_subject.html"
        output.write_text("<!doctype html><html><body>TEST FIXTURE</body></html>", encoding="utf8")
        prompt = self.case / "synthetic_test_prompt.txt"
        prompt.write_text("TEST ONLY", encoding="utf8")
        path = self.case / "synthetic_manifest.json"
        write(path, {"case_id": "synthetic", "subject_kind": "model_output", "model_id": "SYNTHETIC UNIT TEST",
                     "output_path": str(output), "output_sha256": sha(output), "input_sha256": sha(self.case / "input.json"),
                     "generation_prompt_path": str(prompt), "generation_prompt_sha256": sha(prompt),
                     "rules_bundle_id": bundle_id, "generated_at": generated_at})
        return path

    def test_same_bundle_with_new_validation_accepts_generation_after_original_freeze(self):
        validation = self.root / "validation.json"
        write(validation, {"bundle_id": self.first["bundle_id"], "technical_status": "PASS", "gt_status": "PASS", "mandatory_unresolved": 0})
        with patch('scripts.eval_rules_generation.runtime.validation_record.verified_gt',return_value=True):
            updated = self.next_release(validation=validation)
        self.assertEqual(updated["bundle_id"], self.first["bundle_id"])
        self.assertEqual(updated["frozen_at"], self.original_time)
        self.assertEqual(updated["issued_at"], self.issue_time)
        self.assertEqual(updated["previous_release"]["sha256"], sha(self.first_path))
        with patch('scripts.eval_rules_generation.runtime.validation_record.verified_gt',return_value=True):
            self.assertEqual(release.validate(self.second_path)["frozen_at"], self.original_time)
        identity, _ = subject_identity(updated, self.case, self.synthetic_manifest(updated["bundle_id"]))
        self.assertEqual(identity["generated_at"], "2026-09-02T00:00:00+00:00")
        self.assertTrue(updated["checks"]["technical_validation"])
        self.assertTrue(updated["publication_ready"])
        self.assertEqual(set(updated['checks']),release.V6_CHECK_KEYS)

    def test_without_previous_release_the_new_freeze_does_not_inherit_time(self):
        updated = self.next_release(previous=False)
        self.assertEqual(updated["frozen_at"], self.issue_time)
        self.assertNotIn("previous_release", updated)
        with self.assertRaisesRegex(ValueError, "predates rules freeze"):
            subject_identity(updated, self.case, self.synthetic_manifest(updated["bundle_id"]))

    def test_source_code_change_rejects_inheritance(self):
        self.code.write_text("# TEST ONLY changed executor\n", encoding="utf8")
        with self.assertRaisesRegex(ValueError, "inventory changed|source changed"):
            self.next_release()
        self.assertFalse(self.second_path.exists())

    def test_dependency_change_rejects_inheritance(self):
        with patch.object(release, "version", return_value="TEST-2.0"):
            with self.assertRaisesRegex(ValueError, "dependency mismatch"):
                self.next_release()
        self.assertFalse(self.second_path.exists())

    def test_rule_source_change_rejects_inheritance(self):
        write(self.case / "input.json", {"case_id": "synthetic", "requirements": "TEST CHANGED RULE"})
        with self.assertRaisesRegex(ValueError, "inventory changed|source changed"):
            self.next_release()
        self.assertFalse(self.second_path.exists())

    def test_different_bundle_paths_cannot_inherit_valid_predecessor(self):
        alternate_runtime = self.case / "alternate_runtime"
        alternate_runtime.mkdir()
        with patch.object(release, "now", return_value=self.issue_time):
            with self.assertRaisesRegex(ValueError, "not the identical frozen bundle"):
                release.freeze(self.case, self.preparation, alternate_runtime, self.second_path,
                               previous_release=self.first_path)
        self.assertFalse(self.second_path.exists())

    def test_chain_retains_first_freeze_and_checks_previous_record_hash(self):
        second = self.next_release()
        third_path = self.root / "releases" / "approved_record.json"
        with patch.object(release, "now", return_value="2026-09-05T00:00:00+00:00"):
            third = release.freeze(self.case, self.preparation, self.runtime, third_path, previous_release=self.second_path)
        self.assertEqual(third["frozen_at"], self.original_time)
        self.assertEqual(release.validate(third_path)["frozen_at"], self.original_time)
        second["issued_at"] = "2026-09-04T00:00:00+00:00"
        write(self.second_path, second)
        with self.assertRaisesRegex(ValueError, "previous release record changed"):
            release.validate(third_path)

    def test_subject_before_original_freeze_is_still_rejected(self):
        updated = self.next_release()
        manifest = self.synthetic_manifest(updated["bundle_id"], "2026-08-31T00:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "predates rules freeze"):
            subject_identity(updated, self.case, manifest)

    def test_forged_inherited_date_is_rejected(self):
        updated = self.next_release()
        updated["frozen_at"] = "2026-08-01T00:00:00+00:00"
        write(self.second_path, updated)
        with self.assertRaisesRegex(ValueError, "original freeze timestamp"):
            release.validate(self.second_path)


if __name__ == "__main__":
    unittest.main()
