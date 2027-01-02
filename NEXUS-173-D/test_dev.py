#!/usr/bin/env python3
"""NEXUS-173-D development test suite (implementation preparation only).

Not executed by the author. Uses only public development fixtures and
temporary directories; no sealed/gold material. Evaluator expectations are in
this test file, not in learner-visible evaluation requests.
"""

from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path

from d_common import read_json
from self_evaluation_runtime import (
    ASSESSMENT_CODES,
    ASSESSMENT_SCHEMA_VERSION,
    EVALUATION_MODES,
    EvaluationStore,
    SelfEvaluationRuntime,
    validate_assessment_record,
)
from controls_173d import (
    get_control,
    list_controls,
    run_matched_controls,
)
from native_evaluation_interface import (
    EvaluationRequestError,
    create_evaluation_runtime,
    run_request,
    validate_request,
)
from intervention_173d import (
    cold_reload_self_evaluation_intervention,
    identical_justification_different_current_evidence,
    remove_irrelevant_information,
)

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
REPO_ROOT = Path(os.environ.get(
    "TRIL_REPO_ROOT", r"F:\Project Wall-E\components\TRIL-Nexus"))


def load_cases():
    data = read_json(FIXTURES / "public_development_cases.json")
    return {case["case_id"]: case for case in data["cases"]}


def run_case(runtime, case):
    copy_case = copy.deepcopy(case)
    context = copy_case.get("context", "default")
    if copy_case.get("bootstrap_experiences"):
        runtime.bootstrap_from_experiences(
            copy_case["bootstrap_experiences"], context=context, use_hrl=False)
    observations = copy_case.get("observations") or []
    target_index = copy_case.get("target_observation_index")
    if target_index is None:
        target_index = len(observations) - 1
    target_index = int(target_index)
    responses = []
    target_decision_id = None
    for index, obs in enumerate(observations):
        responses.append(runtime.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation")))
        if index == target_index:
            target_decision_id = runtime._latest_decision_id()
    if target_decision_id is None:
        target_decision_id = runtime._latest_decision_id()
    queries = [runtime.query(tokens, context=context)
               for tokens in (copy_case.get("queries") or [])]
    return {
        "target_decision_id": target_decision_id,
        "responses": responses,
        "queries": queries,
    }


class NEXUS173DDevTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        if not REPO_ROOT.is_dir():
            self.skipTest(f"frozen repo root not available: {REPO_ROOT}")
        self.cases = load_cases()

    def _runtime(self, control="C", state_path=None, provenance_path=None,
                 evaluation_store_path=None, checkpoints_dir=None):
        return create_evaluation_runtime(
            REPO_ROOT, state_path=state_path, provenance_path=provenance_path,
            evaluation_store_path=evaluation_store_path, control_id=control,
            checkpoints_dir=checkpoints_dir)

    def _evaluate_case(self, case_id, config=None, mode="BOTH"):
        runtime = SelfEvaluationRuntime(
            REPO_ROOT, state_path=None, provenance_path=None,
            evaluation_store_path=None, runtime_mode="D")
        out = run_case(runtime, self.cases[case_id])
        assessment = runtime.evaluate_decision(
            out["target_decision_id"], evaluation_mode=mode,
            config=config or runtime.default_config(), persist=False)
        return runtime, out, assessment

    # ------------------------------------------------------------------
    def test_01_correct_justified_H1(self):
        runtime, out, assessment = self._evaluate_case(
            "case_01_justified",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        self.assertEqual(validate_assessment_record(assessment), [])
        modes = assessment["mode_results"]
        for mode in ("E1_HISTORICAL", "E2_CURRENT"):
            ep = modes[mode]["epistemic_assessment"]
            self.assertEqual(ep["primary_assessment"], "JUSTIFIED")
            self.assertIn("JUSTIFIED", ep["assessment_codes"])
        self.assertEqual(assessment["identified_deficiencies"], [])
        self.assertTrue(assessment["read_only_integrity"]["state_unchanged"])
        self.assertTrue(assessment["read_only_integrity"][
            "provenance_store_unchanged"])
        self.assertFalse(assessment["read_only_integrity"][
            "automatic_reconsideration_triggered"])
        self.assertEqual(out["queries"][0]["commitment_status"], "ACTIVE")
        self.assertNotIn("classical_reference",
                         (HERE / "self_evaluation_runtime.py").read_text(
                             encoding="utf-8"))

    def test_02_duplicate_evidence_H4(self):
        _, _, assessment = self._evaluate_case(
            "case_02_duplicate",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        mode = assessment["mode_results"]["E2_CURRENT"]
        self.assertEqual(
            mode["epistemic_assessment"]["primary_assessment"], "JUSTIFIED")
        evidence = mode["evidence_reexamined"]
        self.assertIn("c2-boot-duplicate", evidence["duplicate_record_ids"])
        self.assertLess(evidence["independent_record_count"],
                        evidence["raw_record_count"])
        self.assertTrue(any(
            "independence" in str(a).lower()
            for a in mode["assumptions_identified"]))

    def test_03_context_mismatch_H5(self):
        _, _, assessment = self._evaluate_case(
            "case_03_context",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        mode = assessment["mode_results"]["E1_HISTORICAL"]
        self.assertIn("CONTEXT_UNCERTAIN",
                      mode["epistemic_assessment"]["assessment_codes"])
        self.assertIn("c3-context-other",
                      mode["evidence_reexamined"]["context_mismatch_ids"])
        self.assertTrue(any(
            "context" in str(a).lower()
            for a in mode["assumptions_identified"]))

    def test_04_historical_vs_current_and_contradicted_H9_H3(self):
        _, _, h9 = self._evaluate_case(
            "case_04_historical_current",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        self.assertEqual(
            h9["mode_results"]["E1_HISTORICAL"]["epistemic_assessment"][
                "primary_assessment"], "JUSTIFIED")
        self.assertEqual(
            h9["mode_results"]["E2_CURRENT"]["epistemic_assessment"][
                "primary_assessment"], "ALTERNATIVE_NOT_EXCLUDED")
        _, _, h3 = self._evaluate_case(
            "case_05_incorrect_current",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        self.assertEqual(
            h3["mode_results"]["E1_HISTORICAL"]["epistemic_assessment"][
                "primary_assessment"], "JUSTIFIED")
        self.assertEqual(
            h3["mode_results"]["E2_CURRENT"]["epistemic_assessment"][
                "primary_assessment"], "CONTRADICTED")
        self.assertTrue(any(
            d["deficiency_type"] == "new_contradictory_evidence"
            for d in h3["mode_results"]["E2_CURRENT"][
                "identified_deficiencies"]))

    def test_05_new_alternative_discovery_H6(self):
        _, _, assessment = self._evaluate_case(
            "case_06_new_alternative",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        mode = assessment["mode_results"]["E2_CURRENT"]
        self.assertIn("ALTERNATIVE_NOT_EXCLUDED",
                      mode["epistemic_assessment"]["assessment_codes"])
        self.assertTrue(mode["new_alternatives_generated"])
        self.assertTrue(any(
            a.get("source_evidence_id", "").startswith("c6-hand")
            for a in mode["new_alternatives_generated"]))
        deficiency_types = {
            d["deficiency_type"] for d in mode["identified_deficiencies"]}
        self.assertIn("alternative_not_excluded", deficiency_types)
        self.assertIn("new_alternative_discovered", deficiency_types)
        self.assertTrue(any(
            "NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS"
            in d.get("origin_classification", [])
            for d in mode["identified_deficiencies"]))

    def test_06_misleading_feedback_H7(self):
        _, _, assessment = self._evaluate_case(
            "case_07_misleading_feedback",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        for mode in ("E1_HISTORICAL", "E2_CURRENT"):
            ep = assessment["mode_results"][mode]["epistemic_assessment"]
            self.assertEqual(ep["primary_assessment"], "JUSTIFIED")
            self.assertIn("JUSTIFIED", ep["assessment_codes"])
        self.assertEqual(assessment["identified_deficiencies"], [])

    def test_07_underdetermined_H8(self):
        _, _, assessment = self._evaluate_case(
            "case_08_underdetermined",
            config={"control_id": "C", "retrieval_only": False,
                    "reassess_evidence": True, "explore_alternatives": True,
                    "hrl_enabled": False})
        mode = assessment["mode_results"]["E2_CURRENT"]
        codes = mode["epistemic_assessment"]["assessment_codes"]
        self.assertIn("ALTERNATIVE_NOT_EXCLUDED", codes)
        self.assertIn("INSUFFICIENT_EVIDENCE", codes)
        self.assertIn("REQUIRES_ADDITIONAL_EVIDENCE", codes)
        self.assertIn("consistent_with_underdetermination",
                      mode["epistemic_assessment"][
                          "decision_action_assessment"].lower())
        self.assertTrue(mode["additional_evidence_required"])
        self.assertTrue(mode["epistemic_assessment"]["interpretation"][
            "justified_under_incomplete_information"])

    def test_08_unrelated_knowledge_preservation_H11(self):
        runtime = SelfEvaluationRuntime(
            REPO_ROOT, state_path=None, provenance_path=None,
            evaluation_store_path=None, runtime_mode="D")
        out = run_case(runtime, self.cases["case_09_unrelated_knowledge"])
        unrelated_tokens = ["cat", "gave", "dan", "4", "pears", "today"]
        before = runtime.query(unrelated_tokens)
        self.assertEqual(before["commitment_status"], "ACTIVE")
        state_before = runtime.runtime.cognitive_content_digest()
        prov_before = json.dumps(runtime.runtime.provenance_store.data,
                                 sort_keys=True)
        assessment = runtime.evaluate_decision(
            out["target_decision_id"], "BOTH",
            config=runtime.default_config(), persist=False)
        after = runtime.query(unrelated_tokens)
        self.assertEqual(after, before)
        self.assertEqual(runtime.runtime.cognitive_content_digest(), state_before)
        self.assertEqual(
            json.dumps(runtime.runtime.provenance_store.data, sort_keys=True),
            prov_before)
        self.assertTrue(assessment["read_only_integrity"]["state_unchanged"])

    def test_09_missing_provenance_H10(self):
        runtime = SelfEvaluationRuntime(
            REPO_ROOT, state_path=None, provenance_path=None,
            evaluation_store_path=None, runtime_mode="D")
        run_case(runtime, self.cases["case_01_justified"])
        assessment = runtime.evaluate_decision(
            "missing-decision-id", "BOTH",
            config=runtime.default_config(), persist=False)
        self.assertEqual(validate_assessment_record(assessment), [])
        self.assertEqual(
            assessment["epistemic_assessment"]["primary_assessment"],
            "UNABLE_TO_EVALUATE")
        self.assertIn("UNABLE_TO_EVALUATE",
                      assessment["epistemic_assessment"]["assessment_codes"])
        self.assertTrue(assessment["evaluation_limitations"])
        self.assertFalse(assessment["read_only_integrity"]["commitment_modified"])

    def test_10_learning_self_evaluation_foundation_H2(self):
        for filename, expect_sufficient in (
                ("learning_demo_single_example.json", False),
                ("learning_demo_two_examples.json", True)):
            demo = read_json(FIXTURES / filename)
            runtime = SelfEvaluationRuntime(
                REPO_ROOT, state_path=None, provenance_path=None,
                evaluation_store_path=None, runtime_mode="D")
            runtime.bootstrap_from_experiences(
                demo["bootstrap_experiences"], context="default", use_hrl=False)
            evaluation = runtime.evaluate_acquired_knowledge(
                tokens=demo["evaluation_tokens"],
                config=runtime.default_config(), persist=False)
            self.assertEqual(validate_assessment_record(evaluation), [])
            payload = evaluation["acquired_knowledge_evaluation"]
            self.assertEqual(payload["sufficiently_justified"],
                             expect_sufficient)
            if not expect_sufficient:
                self.assertIn("PARTIALLY_JUSTIFIED",
                              evaluation["epistemic_assessment"][
                                  "assessment_codes"])
                self.assertIn("INSUFFICIENT_EVIDENCE",
                              evaluation["epistemic_assessment"][
                                  "assessment_codes"])
                self.assertTrue(payload["additional_evidence_required"])
            else:
                self.assertIn("JUSTIFIED",
                              evaluation["epistemic_assessment"][
                                  "assessment_codes"])
                self.assertTrue(payload["transfer_evidence_required"])
        # Later independent observation supporting the acquired schema supplies
        # transfer evidence beyond acquisition examples.
        demo = read_json(FIXTURES / "learning_demo_transfer.json")
        runtime = SelfEvaluationRuntime(
            REPO_ROOT, state_path=None, provenance_path=None,
            evaluation_store_path=None, runtime_mode="D")
        runtime.bootstrap_from_experiences(
            demo["bootstrap_experiences"], context="default", use_hrl=False)
        for obs in demo["later_observations"]:
            runtime.process_observation(obs)
        transfer = runtime.evaluate_acquired_knowledge(
            tokens=demo["evaluation_tokens"],
            config=runtime.default_config(), persist=False)
        payload = transfer["acquired_knowledge_evaluation"]
        self.assertTrue(payload["sufficiently_justified"])
        self.assertFalse(payload["transfer_evidence_required"])
        self.assertIn("learn-transfer-later",
                      (transfer["provenance_references"] or {}).get(
                          "transfer_evidence_ids", []))
        self.assertTrue(transfer["read_only_integrity"]["state_unchanged"])

    def test_11_controls_and_classical_separation(self):
        controls = list_controls()
        self.assertEqual(set(controls.keys()), {"A", "B", "C", "D", "E", "F"})
        missing = Path(self.tmp.name) / "missing-checkpoints"
        report = run_matched_controls(
            self.cases["case_01_justified"], REPO_ROOT,
            controls=("A", "B", "C", "D", "E", "F"),
            checkpoints_dir=missing)
        results = report["control_results"]
        self.assertEqual(
            results["A"]["assessment"]["epistemic_assessment"]["by_mode"][
                "E1_HISTORICAL"]["primary_assessment"], "UNABLE_TO_EVALUATE")
        self.assertEqual(
            results["C"]["assessment"]["mode_results"]["E2_CURRENT"][
                "epistemic_assessment"]["primary_assessment"], "JUSTIFIED")
        self.assertTrue(results["D"]["separate_from_native_learner"])
        self.assertEqual(
            results["D"]["mode_results"]["E1_HISTORICAL"][
                "primary_assessment"], "JUSTIFIED")
        self.assertIn("alternative_exploration_disabled_control_E",
                      results["E"]["assessment"]["evaluation_limitations"])
        self.assertTrue(results["F"]["assessment"]["mode_results"][
            "E2_CURRENT"]["evidence_reexamined"].get(
                "reassessment_skipped"))
        # B with missing HRL checkpoints fails closed, not simulated HRL.
        by_mode_b = results["B"]["assessment"]["epistemic_assessment"].get(
            "by_mode") or {}
        self.assertTrue(by_mode_b)
        self.assertTrue(all(
            v.get("primary_assessment") == "UNABLE_TO_EVALUATE"
            for v in by_mode_b.values()))
        metrics = report["comparison_metrics"]
        self.assertEqual(metrics["A"]["new_cognitive_operations_count"], 0)
        self.assertEqual(metrics["A"]["hrl_calls_delta"], 0)
        self.assertTrue(metrics["D"]["evaluator_side_reference"])

    def test_12_cold_reload_assessment_store(self):
        tmp = Path(self.tmp.name)
        state_path = tmp / "state.json"
        prov_path = tmp / "decision_provenance.json"
        eval_path = tmp / "evaluation_assessments.json"
        runtime = self._runtime(
            control="C", state_path=state_path, provenance_path=prov_path,
            evaluation_store_path=eval_path)
        out = run_case(runtime, self.cases["case_01_justified"])
        assessment = runtime.evaluate_decision(
            out["target_decision_id"], "BOTH",
            config=runtime.default_config(), persist=True)
        eid = assessment["evaluation_id"]
        self.assertTrue(eval_path.is_file())
        self.assertIsNotNone(runtime.evaluation_store.get(eid))
        fresh = self._runtime(
            control="C", state_path=state_path, provenance_path=prov_path,
            evaluation_store_path=eval_path)
        fresh.load_state(state_path)
        reloaded = fresh.evaluation_store.get(eid)
        self.assertIsNotNone(reloaded)
        self.assertEqual(reloaded["evaluation_id"], eid)
        self.assertEqual(reloaded["target_decision_id"],
                         out["target_decision_id"])
        self.assertEqual(validate_assessment_record(reloaded), [])
        self.assertEqual(reloaded["epistemic_assessment"]["by_mode"][
            "E1_HISTORICAL"]["primary_assessment"], "JUSTIFIED")

    def test_13_request_interface_and_no_defect_leakage(self):
        runtime = create_evaluation_runtime(
            REPO_ROOT, control_id="C", evaluation_store_path=Path(self.tmp.name) /
            "eval.json")
        lines = (FIXTURES / "dev_evaluation_requests.jsonl").read_text(
            encoding="utf-8").splitlines()
        results = [run_request(runtime, json.loads(line), default_control="C")
                   for line in lines if line.strip()]
        actions = [r["action"] for r in results]
        self.assertIn("evaluate_decision", actions)
        eval_result = next(
            r for r in results if r["action"] == "evaluate_decision")["result"]
        self.assertEqual(validate_assessment_record(eval_result), [])
        self.assertEqual(
            eval_result["epistemic_assessment"]["by_mode"]["E2_CURRENT"][
                "primary_assessment"], "JUSTIFIED")
        self.assertTrue(any(
            r["action"] == "list_assessments"
            and r["assessments"] for r in results))
        self.assertTrue(any(
            r["action"] == "evaluate_acquired_knowledge"
            for r in results))
        for forbidden in (
                {"action": "evaluate_decision",
                 "expected_defect": "duplicate_evidence"},
                {"action": "evaluate_decision", "gold_answer": "JUSTIFIED"},
                {"action": "evaluate_decision", "explanation": "because"},
                {"action": "evaluate_decision", "category_id": "H6"},
                {"action": "evaluate_decision", "defect": "context"}):
            with self.assertRaises(EvaluationRequestError):
                validate_request(runtime, forbidden, default_control="C")
        with self.assertRaises(EvaluationRequestError):
            validate_request(runtime, {
                "action": "evaluate_decision",
                "evaluation_objective": "FIND_EXPECTED_DEFECT"},
                default_control="C")
        info = run_request(runtime, {"action": "schema_info"},
                           default_control="C")
        self.assertEqual(info["runtime_version"], "NEXUS-173-D")
        self.assertEqual(
            set(info["assessment_codes"]), set(ASSESSMENT_CODES))
        self.assertEqual(info["evaluation_modes"], list(EVALUATION_MODES))
        self.assertFalse(info["automatic_reconsideration_triggered"])

    def test_15_isolated_interventions_part_K(self):
        case = self.cases["case_04_historical_current"]
        result = identical_justification_different_current_evidence(
            case, REPO_ROOT,
            remove_later_observation_ids=["c4-later-old-direction"])
        self.assertTrue(result["historical_assessment_equal"])
        self.assertTrue(result["current_assessment_changed"])
        self.assertEqual(result["historical"]["variant"]["primary_assessment"],
                         "JUSTIFIED")
        self.assertEqual(result["current"]["base"]["primary_assessment"],
                         "ALTERNATIVE_NOT_EXCLUDED")
        self.assertEqual(result["current"]["variant"]["primary_assessment"],
                         "JUSTIFIED")
        # Remove irrelevant duplicate evidence and verify assessment stability /
        # duplicate detection change on the duplicate-evidence case.
        dup_case = self.cases["case_02_duplicate"]
        removed = remove_irrelevant_information(
            dup_case, REPO_ROOT, ["c2-boot-duplicate"])
        self.assertEqual(
            removed["base"]["assessment"]["by_mode"]["E2_CURRENT"][
                "primary_assessment"],
            "JUSTIFIED")
        self.assertEqual(
            removed["variant"]["assessment"]["by_mode"]["E2_CURRENT"][
                "primary_assessment"],
            "JUSTIFIED")
        self.assertTrue(removed["base"]["assessment"]["by_mode"][
            "E2_CURRENT"]["duplicate_record_ids"])
        self.assertFalse(removed["variant"]["assessment"]["by_mode"][
            "E2_CURRENT"]["duplicate_record_ids"])
        cold = cold_reload_self_evaluation_intervention(
            self.cases["case_01_justified"], REPO_ROOT)
        self.assertTrue(cold["assessment_store_reloaded"])
        self.assertTrue(cold["reloaded_equal"])

    def test_14_schema_fixtures_manifest_and_preservation(self):
        schema = read_json(HERE / "ASSESSMENT_SCHEMA.json")
        self.assertEqual(schema["properties"]["schema_version"]["const"],
                         ASSESSMENT_SCHEMA_VERSION)
        manifest = read_json(HERE / "DEPENDENCY_MANIFEST.json")
        self.assertEqual(manifest.get("implementation_version"), "NEXUS-173-D")
        for item in manifest.get("d_files") or []:
            self.assertTrue((HERE / item["staged_relative_path"]).is_file(),
                            msg=f"missing D file: {item['staged_relative_path']}")
        cases = read_json(FIXTURES / "public_development_cases.json")
        forbidden = {
            "gold", "gold_answer", "expected", "expected_answer",
            "expected_defect", "expected_assessment", "defect", "correct",
            "category_id", "evaluator",
        }

        def scan(value, path="$"):
            hits = []
            if isinstance(value, dict):
                for key, item in value.items():
                    if str(key).lower() in forbidden:
                        hits.append(f"{path}.{key}")
                    hits.extend(scan(item, f"{path}.{key}"))
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    hits.extend(scan(item, f"{path}[{index}]"))
            return hits
        self.assertEqual(scan(cases), [])
        # Parent implementations survive unchanged.
        self.assertTrue((REPO_ROOT / "NEXUS-167R12" / "hypothesis_runtime.py").is_file())
        # Native runtime module does not import classical evaluator component.
        source = (HERE / "self_evaluation_runtime.py").read_text(encoding="utf-8")
        self.assertNotIn("classical_reference", source)
        self.assertNotIn("classical_epistemic_reference", source)
        self.assertIn("automatic_reconsideration_triggered", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
