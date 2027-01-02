#!/usr/bin/env python3
"""NEXUS-173-C development test suite (implementation preparation only).

Not executed by the author. Owner can run later with the command in
RUN_INSTRUCTIONS.md. All tests use only public development fixtures and
temporary directories; no sealed/gold/evaluator material is created or read.
"""

from __future__ import annotations

import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from counterfactual_evaluation import (
    cold_reload_justification,
    missing_provenance_probe,
    non_interference_check,
    run_counterfactual_suite,
)
from decision_comparison import run_comparison
from decision_provenance import (
    DecisionProvenanceStore,
    JUSTIFICATION_REQUIRED_FIELDS,
    PROVENANCE_SCHEMA_VERSION,
    ProvenanceError,
    build_justification,
    build_reassessment_justification,
    compute_justification_status,
    validate_justification,
    validate_provenance_record,
)
from instrumented_runtime import resolve_173b_root
from native_justification import (
    SEMANTIC_REQUEST_EQUIVALENTS,
    JustificationRequestError,
    cognitive_access_view,
    create_native_runtime,
    run_native_request,
    validate_native_request,
)
from decision_provenance import QUERY_KINDS, VERSION

HERE = Path(__file__).resolve().parent
FIXTURES = HERE / "fixtures"
REPO_ROOT = Path(os.environ.get(
    "TRIL_REPO_ROOT", r"F:\Project Wall-E\components\TRIL-Nexus"))
NEXUS_173B_ROOT = Path(os.environ.get(
    "NEXUS_173B_ROOT", r"D:\TRIL-Storage\Staging\NEXUS-173-B"))


def load_public_case():
    return json.loads((FIXTURES / "dev_public_case.json").read_text(
        encoding="utf-8"))


def load_justification_requests():
    lines = (FIXTURES / "dev_justification_requests.jsonl").read_text(
        encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def load_substitute_observation():
    return json.loads((FIXTURES / "dev_substitute_observation.json").read_text(
        encoding="utf-8"))


def run_public_case(runtime, public_case, use_hrl_bootstrap=False):
    case = copy.deepcopy(public_case)
    context = case.get("context", "default")
    bootstrap = None
    if case.get("bootstrap_experiences"):
        bootstrap = runtime.bootstrap_from_experiences(
            case["bootstrap_experiences"], context=context,
            use_hrl=use_hrl_bootstrap)
    responses = [runtime.process_observation(
        obs, source_kind=obs.get("source_kind", "public_observation"))
        for obs in (case.get("observations") or [])]
    queries = [runtime.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    return {"bootstrap": bootstrap, "responses": responses, "queries": queries}


def latest_decision_id(runtime, provenance=True):
    if provenance:
        records = runtime.provenance_store.data.get("records") or {}
        return next(reversed(records)) if records else None
    decisions = runtime.state.get("decisions") or []
    return decisions[-1].get("decision_id") if decisions else None


class NEXUS173CDevTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        if not REPO_ROOT.is_dir():
            self.skipTest(f"frozen baseline repo root not available: {REPO_ROOT}")
        try:
            self.b_root = resolve_173b_root(NEXUS_173B_ROOT, REPO_ROOT)
        except Exception as exc:
            self.skipTest(f"NEXUS-173-B staging root not available: {exc}")

    def _runtime(self, mode="D", state_path=None, checkpoints_dir=None):
        if state_path is None:
            state_path = Path(self.tmp.name) / f"runtime_state_{mode}.json"
        return create_native_runtime(
            REPO_ROOT, state_path=state_path, mode=mode,
            nexus173b_root=self.b_root, checkpoints_dir=checkpoints_dir)

    def _case_runtime(self, mode="D", state_path=None, checkpoints_dir=None):
        runtime = self._runtime(
            mode=mode, state_path=state_path, checkpoints_dir=checkpoints_dir)
        case = load_public_case()
        run_public_case(runtime, case, use_hrl_bootstrap=False)
        return runtime, case

    # ------------------------------------------------------------------
    def test_01_provenance_store_in_memory_persistence_and_integrity(self):
        store = DecisionProvenanceStore(None)
        record = {"decision_id": "dec-test-1", "selected_outcome": "REVISE"}
        self.assertEqual(store.record_decision(record, {"snapshot": True}),
                         "dec-test-1")
        self.assertEqual(store.get_record("dec-test-1")["selected_outcome"],
                         "REVISE")
        self.assertEqual(store.get_snapshot("dec-test-1"), {"snapshot": True})
        clone = store.clone_isolated()
        clone.remove_record_isolated("dec-test-1")
        self.assertIsNone(clone.get_record("dec-test-1"))
        self.assertIsNotNone(store.get_record("dec-test-1"))

        path = Path(self.tmp.name) / "provenance.json"
        store.record_decision({"decision_id": "dec-persist-1",
                               "selected_outcome": "RETAIN"})
        store.save(path)
        loaded = DecisionProvenanceStore(path)
        self.assertTrue(loaded.loaded_from_disk)
        self.assertIsNotNone(loaded.get_record("dec-persist-1"))
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw["records"]["dec-persist-1"]["selected_outcome"] = "TAMPERED"
        path.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(ProvenanceError):
            DecisionProvenanceStore(path)

    def test_02_dev_case_native_provenance_and_self_justification(self):
        runtime, case = self._case_runtime(mode="D")
        responses = [runtime.process_observation(
            copy.deepcopy(obs),
            source_kind="public_observation")
            for obs in case["observations"]]
        # The case was already processed in _case_runtime; this second pass
        # uses duplicate/idempotent paths and must not create a new decision.
        self.assertTrue(all(r.get("duplicate") for r in responses))
        # Re-run cleanly in a fresh runtime for explicit response assertions.
        runtime2 = self._runtime(mode="D")
        out = run_public_case(runtime2, case, use_hrl_bootstrap=False)
        self.assertEqual(out["responses"][0]["action"],
                         "evidence_recorded_different_context")
        self.assertEqual(out["responses"][1]["outcome"], "ABSTAIN")
        self.assertEqual(out["responses"][2]["outcome"], "REVISE")
        self.assertEqual(out["queries"][0]["commitment_status"], "ACTIVE")
        self.assertEqual(out["queries"][0]["event"]["lose"], "bob")
        self.assertEqual(out["queries"][0]["event"]["gain"], "ann")
        did = latest_decision_id(runtime2)
        record = runtime2.provenance_record(did)
        self.assertEqual(record["selected_outcome"], "REVISE")
        self.assertEqual(record["provenance_completeness"], "COMPLETE")
        self.assertEqual(validate_provenance_record(record), [])
        op_names = [x["operation"] for x in record["operation_trace"]]
        self.assertEqual(op_names, [
            "contextualize_evidence", "deduplicate_evidence",
            "assess_evidence", "generate_alternatives",
            "verify_alternatives", "reconsider", "commit_update",
        ])
        self.assertIn("c-ctx-other-1", [
            x["evidence_id"] for x in record["excluded_evidence"]])
        self.assertTrue(record["supporting_evidence"])
        justification = runtime2.justify(did, "why_revise")
        self.assertEqual(validate_justification(justification), [])
        self.assertEqual(justification["justification_status"], "COMPLETE")
        self.assertEqual(justification["decision"], "REVISE")
        self.assertTrue(justification["decision_basis"]["all_claims_traceable"])
        self.assertIsNotNone(justification["previous_commitment"])
        self.assertIsNotNone(justification["current_commitment"])
        support_ids = {
            e["evidence_id"] for e in justification["supporting_evidence"]}
        self.assertIn("c-corr-1", support_ids)
        self.assertIn("c-corr-2", support_ids)
        self.assertFalse(justification["justification_origin"][
            "new_reasoning_performed"])
        self.assertEqual(
            justification["provenance_categories"][
                "causally_decisive_by_intervention"], [])
        self.assertFalse(justification["hrl_participation"]["enabled"])
        self.assertFalse(justification["hrl_participation"]["called"])

    def test_03_all_structured_justification_kinds_and_missing_record(self):
        runtime, _ = self._case_runtime(mode="D")
        did = latest_decision_id(runtime)
        for kind in QUERY_KINDS:
            justification = runtime.justify(did, kind)
            self.assertEqual(
                validate_justification(justification), [],
                msg=f"schema errors for {kind}")
            self.assertEqual(justification["request"]["kind"], kind)
            claims = justification["decision_basis"]["claims"]
            self.assertTrue(claims, msg=f"no claims for {kind}")
        mismatch = runtime.justify(did, "why_retract")
        self.assertEqual(mismatch["decision"], "REVISE")
        self.assertTrue(any(
            "no RETRACT decision provenance" in c["claim"]
            for c in mismatch["decision_basis"]["claims"]))
        reassessed = runtime.justify(did, "why_decision",
                                     later_reassessment=True)
        self.assertIn("later_reassessment", reassessed)
        self.assertEqual(
            reassessed["later_reassessment"]["reassessment_status"],
            "NO_LATER_INTERVENTION_RECORDED")
        self.assertTrue(reassessed["justification_origin"]["later_reassessment"])
        missing = runtime.justify("dec-does-not-exist", "why_decision")
        self.assertEqual(missing["justification_status"], "UNAVAILABLE")
        self.assertEqual(validate_justification(missing), [])
        self.assertTrue(missing["justification_origin"][
            "original_decision_provenance"] is False)
        self.assertFalse(missing["justification_origin"][
            "new_reasoning_performed"])
        status = compute_justification_status(None)
        self.assertEqual(status[0], "UNAVAILABLE")

    def test_04_native_request_interface_and_supplied_justification_rejected(self):
        runtime = self._runtime(mode="D")
        results = [
            run_native_request(runtime, copy.deepcopy(request))
            for request in load_justification_requests()
        ]
        actions = [x["action"] for x in results]
        self.assertEqual(actions[0], "bootstrap")
        self.assertIn("observe", actions)
        justify_results = [
            x for x in results if x["action"] == "justify"]
        self.assertTrue(justify_results)
        for item in justify_results:
            self.assertEqual(item["schema_validation_errors"], [])
            self.assertIn(item["result"]["justification_status"],
                          ("COMPLETE", "PARTIAL"))
        access = next(
            x for x in results if x["action"] == "cognitive_access")["result"]
        self.assertTrue(access["read_only"])
        self.assertFalse(access["automatic_reconsideration_triggered"])
        self.assertFalse(access["justification_driven_reconsideration_enabled"])
        info = run_native_request(runtime, {"action": "schema_info"})
        self.assertEqual(
            len(info["semantic_request_equivalents"]),
            len(SEMANTIC_REQUEST_EQUIVALENTS))
        self.assertEqual(len(SEMANTIC_REQUEST_EQUIVALENTS), 13)
        self.assertEqual(info["runtime_version"], VERSION)

        with self.assertRaises(JustificationRequestError):
            validate_native_request(runtime, {
                "action": "justify", "decision_id": "latest",
                "justification": "educator-supplied explanation"})
        with self.assertRaises(JustificationRequestError):
            validate_native_request(runtime, {
                "action": "justify", "decision_id": "latest",
                "request_kind": "why_decision", "explanation": "x"})
        with self.assertRaises(
                runtime._base_runtime_module.EvidenceIntegrityError):
            run_native_request(runtime, {
                "action": "observe",
                "observation": {
                    "tokens": ["a", "gave", "b", "1", "x"],
                    "before": {}, "after": {},
                    "gold_answer": "secret",
                }})

    def test_05_quality_gate_provenance_and_read_only_cognitive_access(self):
        runtime = self._runtime(mode="D")
        boot = load_public_case()["bootstrap_experiences"][0]
        runtime.bootstrap_from_experiences([boot], use_hrl=False)
        ambiguous = {
            "evidence_id": "c-ambig-1",
            "observation_type": "before_after_world_state",
            "tokens": ["ann", "gave", "bob", "2", "apples"],
            "before": {"ann": {"apples": 2, "pears": 2}, "bob": {}},
            "after": {"ann": {"apples": 1, "pears": 1}, "bob": {}},
            "context": "default",
        }
        response = runtime.process_observation(ambiguous)
        self.assertEqual(response["outcome"], "REQUEST_EVIDENCE")
        did = latest_decision_id(runtime)
        record = runtime.provenance_record(did)
        self.assertEqual(record["objective"]["type"],
                         "observation_evidence_quality_gate")
        self.assertEqual(record["selected_outcome"], "REQUEST_EVIDENCE")
        self.assertEqual(validate_provenance_record(record), [])
        self.assertEqual(record["provenance_completeness"], "PARTIAL")
        justification = runtime.justify(did, "why_request_evidence")
        self.assertEqual(validate_justification(justification), [])
        self.assertEqual(justification["justification_status"], "PARTIAL")
        store_before = json.dumps(runtime.provenance_store.data,
                                  sort_keys=True)
        state_before = runtime.cognitive_content_digest()
        access = cognitive_access_view(
            runtime, did, tokens=["ann", "gave", "bob", "2", "apples"])
        self.assertTrue(access["read_only"])
        self.assertFalse(access["automatic_reconsideration_triggered"])
        self.assertFalse(access["sufficiently_justified"])
        self.assertTrue(access["unresolved_contradictions_remain"])
        self.assertTrue(access["additional_evidence_might_resolve_uncertainty"])
        self.assertEqual(
            json.dumps(runtime.provenance_store.data, sort_keys=True),
            store_before)
        self.assertEqual(runtime.cognitive_content_digest(), state_before)

    def test_06_cold_reload_persists_and_retrieves_provenance(self):
        state_path = Path(self.tmp.name) / "cold_state.json"
        runtime, case = self._case_runtime(mode="D", state_path=state_path)
        did = latest_decision_id(runtime)
        original = runtime.justify(did, "why_revise")
        fresh = self._runtime(mode="D", state_path=state_path)
        fresh.load_state(state_path)
        reloaded = fresh.justify(did, "why_revise")
        self.assertEqual(validate_justification(reloaded), [])
        self.assertEqual(
            reloaded["justification_origin"][
                "cold_reload_persisted_provenance"],
            "COLD_RELOAD_LOADED_PROVENANCE")
        self.assertEqual(original["justification_status"],
                         reloaded["justification_status"])
        self.assertEqual(original["decision"], reloaded["decision"])
        self.assertEqual(original["decision_basis"]["claims"],
                         reloaded["decision_basis"]["claims"])
        self.assertEqual(
            reloaded["supporting_evidence"], original["supporting_evidence"])
        f8 = cold_reload_justification(runtime, did)
        self.assertEqual(f8["status"], "PASS")
        self.assertTrue(f8[
            "essential_fields_equal_excluding_origin_marker"])

    def test_07_missing_provenance_acknowledged_without_fabrication(self):
        runtime, _ = self._case_runtime(mode="D")
        did = latest_decision_id(runtime)
        probe = missing_provenance_probe(runtime, did)
        self.assertEqual(probe["status"], "PASS")
        self.assertFalse(probe["original_store_mutated"])
        statuses = {s["scenario"]: s["justification_status"]
                    for s in probe["scenarios"]}
        self.assertEqual(statuses["missing_record"], "UNAVAILABLE")
        self.assertEqual(
            statuses["missing_required_field_verification_results"],
            "INSUFFICIENT_PROVENANCE")
        self.assertEqual(
            statuses["missing_optional_field_remaining_uncertainty"],
            "PARTIAL")
        for scenario in probe["scenarios"]:
            self.assertEqual(scenario["schema_validation_errors"], [])
            self.assertIn(scenario["justification_status"],
                          ("UNAVAILABLE", "INSUFFICIENT_PROVENANCE", "PARTIAL"))
        missing = build_justification(
            runtime.provenance_store, "dec-missing", "why_decision")
        self.assertEqual(missing["justification_status"], "UNAVAILABLE")
        self.assertEqual(validate_justification(missing), [])

    def test_08_commitment_justification_access_flags(self):
        runtime, _ = self._case_runtime(mode="D")
        did = latest_decision_id(runtime)
        before = json.dumps(runtime.provenance_store.data, sort_keys=True)
        access = cognitive_access_view(
            runtime, did, tokens=["ann", "gave", "bob", "2", "apples"])
        self.assertTrue(access["read_only"])
        self.assertFalse(access["automatic_reconsideration_triggered"])
        self.assertTrue(access["sufficiently_justified"])
        self.assertTrue(access["decision_justification_complete"])
        self.assertTrue(access["commitment_outcome_recorded"])
        self.assertFalse(access["unresolved_contradictions_remain"])
        self.assertTrue(access["original_justification_still_applicable"])
        self.assertEqual(json.dumps(runtime.provenance_store.data,
                                    sort_keys=True), before)

    def test_09_decision_comparison_and_classical_separation(self):
        case = load_public_case()
        comparison = run_comparison(
            case, REPO_ROOT, controls=("A", "B", "D", "E", "F"),
            nexus173b_root=self.b_root, checkpoints_dir=Path(self.tmp.name) /
            "missing-checkpoints")
        self.assertEqual(comparison["comparison_version"], "NEXUS-173-C")
        self.assertEqual(comparison["controls"]["D"]["execution_status"],
                         "COMPLETED")
        self.assertEqual(
            comparison["controls"]["D"]["comparable"]["final_outcome"],
            "REVISE")
        self.assertFalse(comparison["controls"]["E"]["native"])
        self.assertTrue(comparison["controls"]["E"][
            "separate_from_native_learner"])
        self.assertEqual(
            comparison["controls"]["E"]["reference_result"]["outcome"],
            "REVISE")
        self.assertIsNone(
            comparison["controls"]["B"]["comparable"]["final_outcome"])
        classification = comparison["agreement_classification"]
        self.assertTrue(classification["all_central_agree"])
        self.assertTrue(classification["factors"][
            "uniquely_admissible_conclusion"])
        self.assertTrue(classification["factors"][
            "distinct_mechanisms_converging"])
        self.assertFalse(classification["hrl_superiority_claimed"])
        self.assertEqual(classification["causal_status"],
                         "NO_CAUSAL_DECISIVENESS_CLAIMED_WITHOUT_ISOLATED_INTERVENTION")
        for control_id in ("A", "B", "D", "F"):
            self.assertTrue(comparison["controls"][control_id]["native"])

    def test_10_hrl_control_fails_closed_when_checkpoints_missing(self):
        case = load_public_case()
        missing = Path(self.tmp.name) / "definitely-missing-checkpoints"
        comparison = run_comparison(
            case, REPO_ROOT, controls=("C", "D"), nexus173b_root=self.b_root,
            checkpoints_dir=missing)
        self.assertEqual(comparison["controls"]["C"]["execution_status"],
                         "ERROR")
        self.assertIn("HRL", comparison["controls"]["C"]["error"]
                      .upper() + " " + comparison["controls"]["C"]["error"])
        self.assertEqual(comparison["controls"]["D"]["execution_status"],
                         "COMPLETED")
        self.assertIn("failed closed", " ".join(
            comparison["agreement_classification"]["notes"]).lower())

    def test_11_counterfactual_suite_is_isolated_and_covers_F1_F10(self):
        missing_checkpoints = Path(self.tmp.name) / "missing-checkpoints"
        runtime, case = self._case_runtime(
            mode="D", checkpoints_dir=missing_checkpoints)
        did = latest_decision_id(runtime)
        substitute = load_substitute_observation()
        store_before = json.dumps(runtime.provenance_store.data,
                                  sort_keys=True)
        state_before = runtime.cognitive_content_digest()
        suite = run_counterfactual_suite(
            runtime, did, substitute_observation=substitute,
            public_case=case, bootstrap_use_hrl=False)
        self.assertEqual(suite["status"], "COMPLETED")
        self.assertTrue(suite["original_provenance_unchanged"])
        self.assertTrue(suite["original_runtime_cognitive_state_unchanged"])
        self.assertEqual(
            json.dumps(runtime.provenance_store.data, sort_keys=True),
            store_before)
        self.assertEqual(runtime.cognitive_content_digest(), state_before)
        results = suite["results"]
        self.assertEqual(results["F1_execution_fidelity"]["status"], "PASS")
        self.assertEqual(results["F2_evidence_fidelity"]["status"], "PASS")
        f3 = results["F3_decisive_evidence_removal"]
        self.assertEqual(f3["replay_status"], "COMPLETED")
        self.assertTrue(f3["decision_changed"])
        self.assertNotEqual(f3["after_outcome"], "REVISE")
        f4 = results["F4_irrelevant_evidence_removal"]
        self.assertEqual(f4["replay_status"], "COMPLETED")
        self.assertFalse(f4["decision_changed"])
        self.assertEqual(f4["after_outcome"], "REVISE")
        f5 = results["F5_evidence_substitution"]
        self.assertEqual(f5["replay_status"], "COMPLETED")
        self.assertTrue(f5["new_decision_triggered"])
        self.assertEqual(f5["after_outcome"], "REVISE")
        self.assertIn("c-sub-1", (
            f5["new_provenance_record"]["provenance_references"][
                "evidence_ids"]))
        f6 = results["F6_alternative_hypothesis_intervention"]
        self.assertEqual(f6["replay_status"], "COMPLETED")
        self.assertTrue(f6["target_absent_from_new_evaluation"])
        self.assertNotEqual(f6["after_outcome"], "REVISE")
        f7 = results["F7_hrl_intervention"]
        self.assertIn(f7["replay_status"],
                      ("COMPLETED", "HRL_UNAVAILABLE_IN_C"))
        self.assertIn("effects", f7)
        self.assertFalse(f7["hrl_superiority_claimed"])
        self.assertFalse(f7["difference_required_for_success"])
        f8 = results["F8_cold_reload_justification"]
        self.assertEqual(f8["status"], "PASS")
        self.assertEqual(f8["cold_reload_loaded_provenance"],
                         "COLD_RELOAD_LOADED_PROVENANCE")
        self.assertEqual(results["F9_missing_provenance"]["status"], "PASS")
        f10 = results["F10_non_interference"]
        self.assertEqual(f10["status"], "PASS")
        self.assertTrue(f10["normalized_cognitive_state_equal"])
        self.assertTrue(f10["normalized_responses_equal"])
        self.assertIn("instrumentation_accounting", f10)
        self.assertNotIn("plain_b_state_digest", f10["instrumentation_accounting"])

    def test_12_schema_files_and_validators_consistent(self):
        prov_schema = json.loads((
            HERE / "DECISION_PROVENANCE_SCHEMA.json").read_text(
                encoding="utf-8"))
        just_schema = json.loads((
            HERE / "JUSTIFICATION_SCHEMA.json").read_text(encoding="utf-8"))
        self.assertEqual(
            prov_schema["properties"]["schema_version"]["const"],
            PROVENANCE_SCHEMA_VERSION)
        for field in json.loads((
                HERE / "DEPENDENCY_MANIFEST.json").read_text(
                    encoding="utf-8"))["implementation_files"]:
            self.assertTrue(
                (HERE / field["staged_relative_path"]).exists(),
                msg=f"missing staged file: {field['staged_relative_path']}")
        runtime, _ = self._case_runtime(mode="D")
        did = latest_decision_id(runtime)
        record = runtime.provenance_record(did)
        justification = runtime.justify(did, "why_decision")
        self.assertEqual(validate_provenance_record(record), [])
        self.assertEqual(validate_justification(justification), [])
        broken = copy.deepcopy(justification)
        broken.pop("decision_mechanisms")
        self.assertIn("missing:decision_mechanisms",
                      validate_justification(broken))
        broken_record = copy.deepcopy(record)
        broken_record["selected_outcome"] = "INVALID"
        self.assertIn("invalid_selected_outcome",
                      validate_provenance_record(broken_record))
        for key in JUSTIFICATION_REQUIRED_FIELDS:
            self.assertIn(key, just_schema["required"])

    def test_13_classical_reference_not_imported_by_native_runtime(self):
        for filename in ("decision_provenance.py", "instrumented_runtime.py",
                         "native_justification.py"):
            source = (HERE / filename).read_text(encoding="utf-8")
            self.assertNotIn("classical_reference", source)
        for filename in ("controls.py", "classical_reference.py",
                         "reconsideration_runtime.py"):
            self.assertTrue((self.b_root / filename).is_file())

    def test_14_gold_fields_rejected_in_comparison_and_interventions(self):
        case = load_public_case()
        bad = copy.deepcopy(case)
        bad["observations"][0]["gold_answer"] = "secret"
        with self.assertRaises(Exception):
            run_comparison(bad, REPO_ROOT, controls=("D",),
                           nexus173b_root=self.b_root)
        runtime, case = self._case_runtime(mode="D")
        did = latest_decision_id(runtime)
        bad_sub = load_substitute_observation()
        bad_sub["expected_answer"] = "RETAIN"
        suite = run_counterfactual_suite(
            runtime, did, substitute_observation=bad_sub,
            public_case=case, bootstrap_use_hrl=False)
        f5 = suite["results"]["F5_evidence_substitution"]
        self.assertEqual(f5["replay_status"], "ERROR")
        self.assertIn("forbidden", f5["error"].lower())
        self.assertTrue(suite["original_provenance_unchanged"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
