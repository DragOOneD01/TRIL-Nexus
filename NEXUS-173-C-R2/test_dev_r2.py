#!/usr/bin/env python3
"""NEXUS-173-C-R2 static validation preparation tests (not executed by author).

Stage 1 runs the preserved NEXUS-173-B regression suite, the corrected
NEXUS-173-C-R1 suite and this R2 static validation suite.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from r2_common import (
    R2_ROOT,
    b_root,
    c_root,
    public_payload_has_forbidden_keys,
    r1_root,
    read_json,
)

REQUIRED_R2_FILES = (
    "validation_runner.py",
    "r2_common.py",
    "agreement_analysis.py",
    "hrl_intervention_runner.py",
    "counterfactual_audit.py",
    "persistence_regression.py",
    "consolidate_results.py",
    "test_dev_r2.py",
    "EXISTING_RESULTS_AUDIT.md",
    "R1_STATIC_REVIEW.md",
    "VALIDATION_MATRIX.json",
    "A_F_COMPARISON_PROTOCOL.md",
    "DECISION_AGREEMENT_ANALYSIS_PROTOCOL.md",
    "F1_F10_VALIDATION_PROTOCOL.md",
    "HRL_INTERVENTION_PROTOCOL.md",
    "NATIVE_JUSTIFICATION_ACCESSIBILITY.md",
    "INDEPENDENT_EVALUATION_PACKAGE.md",
    "DEPENDENCY_MANIFEST.json",
    "RUN_INSTRUCTIONS.md",
    "LIMITATIONS.md",
    "SUMMARY.md",
)


class NEXUS173CR2StaticTests(unittest.TestCase):
    def test_01_parent_implementations_preserved(self):
        for root in (b_root(), c_root(), r1_root()):
            self.assertTrue(root.is_dir(), msg=f"missing preserved root: {root}")
        self.assertTrue((b_root() / "reconsideration_runtime.py").is_file())
        self.assertTrue((b_root() / "controls.py").is_file())
        self.assertTrue((b_root() / "classical_reference.py").is_file())
        self.assertTrue((c_root() / "decision_provenance.py").is_file())
        self.assertTrue((c_root() / "instrumented_runtime.py").is_file())
        self.assertTrue((c_root() / "native_justification.py").is_file())
        self.assertTrue((r1_root() / "test_dev_r1.py").is_file())

    def test_02_r1_correction_static_review(self):
        old_source = (c_root() / "test_dev.py").read_text(encoding="utf-8")
        r1_source = (r1_root() / "test_dev_r1.py").read_text(encoding="utf-8")
        self.assertIn('clone.remove_record_isolated("dec-test-1")',
                      old_source)
        self.assertNotIn('clone = clone.remove_record_isolated("dec-test-1")',
                         old_source)
        self.assertIn('clone = clone.remove_record_isolated("dec-test-1")',
                      r1_source)
        self.assertIn("self.assertIsNone(clone.get_record(\"dec-test-1\"))",
                      r1_source)
        self.assertIn("self.assertIsNotNone(store.get_record(\"dec-test-1\"))",
                      r1_source)
        self.assertIn("NEXUS173CR1DevTests", r1_source)
        self.assertNotIn("skipTest", r1_source)
        self.assertIn("remove_record_isolated", r1_source)

    def test_03_r2_deliverables_exist(self):
        for name in REQUIRED_R2_FILES:
            self.assertTrue((R2_ROOT / name).is_file(),
                            msg=f"missing R2 deliverable: {name}")

    def test_04_manifest_consistency(self):
        manifest = read_json(R2_ROOT / "DEPENDENCY_MANIFEST.json")
        self.assertEqual(manifest.get("validation_version"),
                         "NEXUS-173-C-R2")
        listed = {
            item.get("staged_relative_path")
            for item in (manifest.get("r2_files") or [])
        }
        for name in REQUIRED_R2_FILES:
            self.assertIn(name, listed,
                          msg=f"R2 file not listed in manifest: {name}")
        for name in listed:
            self.assertTrue((R2_ROOT / name).is_file(),
                            msg=f"manifest-listed file missing: {name}")

    def test_05_validation_matrix_required_criteria(self):
        matrix = read_json(R2_ROOT / "VALIDATION_MATRIX.json")
        ids = [row.get("criterion_id") for row in matrix.get("criteria") or []]
        required = {
            "J1_FAITHFULNESS", "J2_EVIDENCE_GROUNDING",
            "J3_OPERATION_GROUNDING", "J4_COMPLETENESS",
            "J5_UNCERTAINTY_REPRESENTATION", "J6_HISTORICAL_CONSISTENCY",
            "J7_COUNTERFACTUAL_SENSITIVITY", "J8_PERSISTENCE",
            "J9_NON_INTERFERENCE", "J10_NATIVE_ACCESSIBILITY",
        }
        self.assertTrue(required.issubset(set(ids)))
        self.assertEqual(matrix.get("experimental_pass"), "NOT_CLAIMED")
        self.assertEqual(matrix.get("cognitive_capability_promotion"), "NONE")
        self.assertEqual(matrix.get("independent_evaluation"), "PENDING")
        for row in matrix.get("criteria") or []:
            self.assertTrue(row.get("pass_policy"))
            self.assertTrue(row.get("failure_policy"))

    def test_06_public_fixtures_remain_public_only(self):
        fixtures = c_root() / "fixtures"
        for name in ("dev_public_case.json", "dev_substitute_observation.json",
                     "dev_justification_requests.jsonl",
                     "dev_cold_reload_requests.jsonl"):
            path = fixtures / name
            self.assertTrue(path.is_file(), msg=f"missing fixture: {name}")
            if path.suffix == ".jsonl":
                for raw in path.read_text(encoding="utf-8").splitlines():
                    line = raw.strip()
                    if line:
                        self.assertEqual(
                            public_payload_has_forbidden_keys(json.loads(line)),
                            [], msg=f"forbidden key in {name}")
            else:
                self.assertEqual(
                    public_payload_has_forbidden_keys(
                        json.loads(path.read_text(encoding="utf-8"))),
                    [], msg=f"forbidden key in {name}")

    def test_07_native_accessibility_static(self):
        native = (c_root() / "native_justification.py").read_text(
            encoding="utf-8")
        instrumented = (c_root() / "instrumented_runtime.py").read_text(
            encoding="utf-8")
        provenance = (c_root() / "decision_provenance.py").read_text(
            encoding="utf-8")
        self.assertIn("def cognitive_access_view", native)
        self.assertIn("automatic_reconsideration_triggered", native)
        self.assertIn("def justify", instrumented)
        self.assertIn("def provenance_snapshot", instrumented)
        self.assertIn("new_reasoning_performed", provenance)
        self.assertNotIn("classical_reference", native)
        self.assertNotIn("classical_reference", instrumented)

    def test_08_runner_and_collector_expose_required_stages(self):
        runner = (R2_ROOT / "validation_runner.py").read_text(encoding="utf-8")
        for token in ("_stage1", "_stage2", "_stage3", "_stage4",
                      "_stage5", "_stage6", "stage_result.json",
                      "unique"):
            self.assertIn(token, runner)
        collector = (R2_ROOT / "consolidate_results.py").read_text(
            encoding="utf-8")
        for token in ("CONSOLIDATED_VALIDATION_REPORT.json",
                      "CONSOLIDATED_VALIDATION_REPORT.md",
                      "remaining_validation_requirements",
                      "existing_results"):
            self.assertIn(token, collector)
        hrl_runner = (R2_ROOT / "hrl_intervention_runner.py").read_text(
            encoding="utf-8")
        for token in ("hrl_invoked",
                      "hrl_performed_meaningful_selection_or_operation_choice",
                      "hrl_observed_final_selection_or_outcome_difference",
                      "hrl_causal_contribution_status"):
            self.assertIn(token, hrl_runner)

    def test_09_existing_artifacts_read_only_expectations(self):
        runs = c_root() / "runs"
        if not runs.is_dir():
            self.skipTest("no existing NEXUS-173-C runs directory")
        # R2 validation tooling must not write into the existing runs folder;
        # this static test records expected source artifact names.
        for name in ("comparison-ABDEF-v1.json", "counterfactual-D-v1.json",
                     "dev-justification-D-v2.jsonl",
                     "dev-justification-C-v1.jsonl",
                     "state-D-v2.json", "state-C-v1.json",
                     "decision_provenance-D-v2.json",
                     "decision_provenance-C-v1.json"):
            self.assertTrue((runs / name).is_file(),
                            msg=f"existing artifact missing: {name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
