#!/usr/bin/env python3
"""NEXUS-173-C-R2 decision-level agreement and A-F comparison analyzer.

Reads a completed NEXUS-173-C A-F comparison JSON and a public case, produces:
- a consistent A-F comparable summary (including explicit representation gaps);
- per-decision C/D/E agreement analysis using recorded native provenance and
  evaluator-side classical reference evaluations on the same public prefixes.

No cognitive decision policy is changed. The classical reference remains
evaluator-side and is never passed to the native learner.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path

from r2_common import (
    b_root,
    ensure_base_sys_path,
    first_prior_schema,
    read_json,
    sha256_file,
    write_json_exclusive,
)

ensure_base_sys_path()
import decision_comparison as c_comparison  # noqa: E402
import decision_provenance as c_provenance  # noqa: E402


def _load_classical_reference_class():
    source = b_root() / "classical_reference.py"
    if not source.is_file():
        raise RuntimeError(f"classical reference source missing: {source}")
    name = "_nexus173c_r2_b_classical_reference"
    existing = sys.modules.get(name)
    if existing is not None:
        return existing.ClassicalTruthMaintenanceReference
    spec = importlib.util.spec_from_file_location(name, str(source))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load classical reference: {source}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod.ClassicalTruthMaintenanceReference


def _justification_summary(record):
    if record is None:
        return None
    store = c_provenance.DecisionProvenanceStore(None)
    store.record_decision(record)
    justification = c_provenance.build_justification(
        store, record.get("decision_id"), "why_decision")
    return {
        "justification_status": justification.get("justification_status"),
        "completeness": copy.deepcopy(justification.get("completeness")),
        "decision": justification.get("decision"),
        "claims_count": len(
            (justification.get("decision_basis") or {}).get("claims") or []),
        "all_claims_traceable": (
            justification.get("decision_basis") or {}).get("all_claims_traceable"),
        "new_reasoning_performed": (
            justification.get("justification_origin") or {}).get(
                "new_reasoning_performed"),
        "validation_errors": c_provenance.validate_justification(justification),
        "justification": justification,
    }


def _decision_record_summary(record):
    if record is None:
        return None
    policy = record.get("deterministic_policy_participation") or {}
    return {
        "decision_id": record.get("decision_id"),
        "trigger_evidence_id": (record.get("objective") or {}).get("evidence_id"),
        "selected_outcome": record.get("selected_outcome"),
        "reason": policy.get("outcome_mapping_reason"),
        "evidence_considered": list(
            (record.get("provenance_references") or {}).get("evidence_ids") or []),
        "excluded_evidence_ids": list(
            (record.get("provenance_references") or {}).get(
                "excluded_evidence_ids") or []),
        "alternative_signatures": [
            a.get("signature") for a in (record.get("evaluated_alternatives") or [])
        ],
        "selected_signature": (
            record.get("selected_candidate") or {}).get("signature"),
        "selection": copy.deepcopy(policy.get("selection")),
        "hrl_participation": copy.deepcopy(record.get("hrl_participation")),
        "commitment_changes": copy.deepcopy(record.get("commitment_changes")),
        "uncertainty": copy.deepcopy(record.get("remaining_uncertainty")),
        "operation_trace": copy.deepcopy(record.get("operation_trace")),
        "provenance_completeness": record.get("provenance_completeness"),
        "justification": _justification_summary(record),
    }


def _record_sequence(records):
    seen = []
    for record in records or []:
        trigger = (record.get("objective") or {}).get("evidence_id")
        key = trigger if trigger is not None else record.get("decision_id")
        if key not in seen:
            seen.append(key)
    return seen


def _find_record(records, trigger):
    for record in records or []:
        if (record.get("objective") or {}).get("evidence_id") == trigger:
            return record
    return None


def _a_f_summary(comparison):
    controls = comparison.get("controls") or {}
    comparable = comparison.get("comparable_decisions") or {}
    summary = {}
    for cid in ("A", "B", "C", "D", "E", "F"):
        result = controls.get(cid)
        if result is None:
            summary[cid] = {
                "present": False,
                "execution_status": "MISSING_FROM_COMPARISON",
                "final_outcome": None,
                "representation_note": (
                    "Control absent from comparison output; must be included in "
                    "the complete A-F run."
                    if cid == "C" else "Control absent from this comparison run."),
            }
            continue
        config = result.get("control_config") or {}
        view = comparable.get(cid) or result.get("comparable") or {}
        latest = result.get("last_decision_provenance")
        latest_summary = _decision_record_summary(latest)
        queries = result.get("queries")
        if cid == "E":
            reference = result.get("reference_result") or {}
            final_outcome = reference.get("outcome")
            justification = {
                "native_justification_available": False,
                "representation": "evaluator-side classical reference result",
                "reason": reference.get("reason"),
            }
        else:
            final_outcome = view.get("final_outcome")
            justification = (
                latest_summary.get("justification")
                if latest_summary is not None else {
                    "native_justification_available": False,
                    "reason": "control produced no reconsideration decision",
                })
        summary[cid] = {
            "present": True,
            "control_id": cid,
            "name": config.get("name") or view.get("control_name"),
            "native": bool(result.get("native")),
            "execution_status": result.get("execution_status"),
            "error": result.get("error"),
            "final_outcome": final_outcome,
            "queries_after_observations": queries,
            "commitment_changes": copy.deepcopy(view.get("commitment_changes")),
            "commitment_state_summary": (
                "available via native queries/status"
                if cid in ("A", "B", "C", "D", "F")
                else "not applicable to evaluator-side reference E"),
            "evidence_considered": copy.deepcopy(view.get("evidence_considered")),
            "evidence_acceptance_exclusion": copy.deepcopy(
                view.get("evidence_acceptance_exclusion")),
            "alternative_hypotheses": copy.deepcopy(
                view.get("alternative_hypotheses")),
            "verification_operations_count": len(
                view.get("verification_operations") or []),
            "operations": copy.deepcopy(
                (latest_summary or {}).get("operation_trace")),
            "actual_hrl_involvement": copy.deepcopy(
                view.get("actual_hrl_involvement")),
            "actual_deterministic_policy_involvement": copy.deepcopy(
                view.get("actual_deterministic_policy_involvement")),
            "decision_justification": justification,
            "remaining_uncertainty": copy.deepcopy(view.get("uncertainty")),
            "computational_effort": {
                "instrumentation_seconds_total": result.get(
                    "instrumentation_seconds_total"),
                "timing_note": (
                    "Wall-clock/instrumentation timing is representation- and "
                    "mechanism-dependent and is not treated as a cognitive "
                    "difference."),
            },
            "last_decision_provenance": latest_summary,
            "representation_note": (
                "A/B/F have no reconsideration decision/provenance in their "
                "control policy; their final outcome is null and commitment "
                "state must be read from queries."
                if cid in ("A", "B", "F") else
                "Evaluator-side classical reference; no native provenance or "
                "persistent learner state."
                if cid == "E" else
                "Native reconsideration provenance with actual operation/HRL trace."
            ),
        }
    requested = list(comparison.get("requested_controls") or [])
    completed = [
        cid for cid in ("A", "B", "C", "D", "E", "F")
        if summary.get(cid, {}).get("execution_status") == "COMPLETED"
    ]
    return {
        "requested_controls": requested,
        "completed_controls": completed,
        "missing_controls": [cid for cid in requested if cid not in controls],
        "controls": summary,
    }


def _decision_level_analysis(comparison, public_case):
    controls = comparison.get("controls") or {}
    c_result = controls.get("C") or {}
    d_result = controls.get("D") or {}
    e_result = controls.get("E") or {}
    records_c = c_result.get("provenance_records") or []
    records_d = d_result.get("provenance_records") or []
    cfg_c = c_result.get("control_config") or {}
    cfg_d = d_result.get("control_config") or {}
    cfg_e = e_result.get("control_config") or {}
    observations = public_case.get("observations") or []
    obs_index_by_id = {
        obs.get("evidence_id"): index
        for index, obs in enumerate(observations)
        if obs.get("evidence_id") is not None
    }
    prior_schema, prior_contexts, prior_source = first_prior_schema(comparison)
    ClassicalReference = _load_classical_reference_class()
    sequence = _record_sequence(records_c)
    for key in _record_sequence(records_d):
        if key not in sequence:
            sequence.append(key)
    entries = []
    for order, trigger in enumerate(sequence):
        rec_c = _find_record(records_c, trigger)
        rec_d = _find_record(records_d, trigger)
        obs_index = obs_index_by_id.get(trigger)
        prefix_result = None
        prefix_error = None
        prefix_case = None
        if obs_index is not None and prior_schema is not None:
            prefix_case = copy.deepcopy(public_case)
            prefix_case["observations"] = copy.deepcopy(observations[:obs_index + 1])
            prefix_case["prior_schema"] = copy.deepcopy(prior_schema)
            prefix_case["prior_contexts"] = list(prior_contexts or ["default"])
            try:
                reference = ClassicalReference(
                    required_corroboration=int(
                        comparison.get("required_corroboration", 2)))
                prefix_result = reference.evaluate(prefix_case)
            except Exception as exc:
                prefix_error = f"{type(exc).__name__}: {exc}"
        elif prior_schema is None:
            prefix_error = "no unique public bootstrap-derived prior schema available"
        elif obs_index is None:
            prefix_error = "trigger evidence id not found in public observations"
        views = {}
        if rec_c is not None:
            views["C"] = c_comparison.comparable_view_from_provenance(rec_c, cfg_c)
        if rec_d is not None:
            views["D"] = c_comparison.comparable_view_from_provenance(rec_d, cfg_d)
        if prefix_result is not None:
            views["E"] = c_comparison.comparable_view_from_classical(
                prefix_result, cfg_e)
        native_like = {}
        if rec_c is not None:
            native_like["C"] = {
                "last_decision_provenance": rec_c,
                "execution_status": "COMPLETED",
            }
        if rec_d is not None:
            native_like["D"] = {
                "last_decision_provenance": rec_d,
                "execution_status": "COMPLETED",
            }
        if prefix_result is not None:
            native_like["E"] = {"reference_result": prefix_result}
        classification = None
        if views:
            classification = c_comparison.classify_agreement(
                views, native_results=native_like)
        entries.append({
            "decision_order": order,
            "trigger_evidence_id": trigger,
            "trigger_observation_index": obs_index,
            "public_prefix_length": (obs_index + 1) if obs_index is not None else None,
            "native_C": _decision_record_summary(rec_c),
            "native_D": _decision_record_summary(rec_d),
            "evaluator_reference_E_prefix": {
                "available": prefix_result is not None,
                "error": prefix_error,
                "scope": (
                    "evaluator-side classical reference evaluated on the public "
                    "observations prefix from the initial prior schema; this is a "
                    "different state/evidence-accounting representation from the "
                    "native iterative reconsideration state and must not be treated "
                    "as identical implementation merely because outcomes agree."
                    if prefix_case is not None else None),
                "prior_schema_source": prior_source,
                "reference_result": prefix_result,
            },
            "agreement_classification": classification,
            "explanation_policy": (
                "Multiple explanations may apply simultaneously; observed outcome "
                "agreement is not experimentally established causal equivalence, "
                "and trace/implementation differences are not by themselves "
                "cognitive mechanism differences."),
        })
    return {
        "prior_schema_source_control": prior_source,
        "decisions_analyzed": len(entries),
        "entries": entries,
        "limitations": [
            "E is an evaluator-side whole-prefix truth-maintenance reference, not a native learner and not an iterative replica of native state.",
            "Public prefix evaluations can differ from native intermediate decisions because native reconsideration counts the public bootstrap experience as an applicable evidence item while E treats the prior schema as given.",
            "Agreement attribution is trace-grounded and does not establish causal equivalence without isolated intervention.",
        ],
    }


def run_analysis(comparison_path, public_case_path, repo_root, output_path):
    comparison = read_json(comparison_path)
    public_case = read_json(public_case_path)
    analysis = {
        "analysis_version": "NEXUS-173-C-R2",
        "comparison_path": str(Path(comparison_path).resolve()),
        "comparison_sha256": sha256_file(comparison_path),
        "public_case_path": str(Path(public_case_path).resolve()),
        "public_case_sha256": sha256_file(public_case_path),
        "repo_root": str(Path(repo_root).resolve()),
        "a_f_comparison_summary": _a_f_summary(comparison),
        "decision_level_agreement_C_D_E": _decision_level_analysis(
            comparison, public_case),
        "methodology": [
            "Read existing recorded comparison/provenance traces; no native decision policy is changed.",
            "Use the preserved NEXUS-173-C classifier and comparable-view functions for trace-grounded classification.",
            "Evaluate control E separately per public observation prefix in the same process only as an evaluator-side reference.",
            "Distinguish observed agreement/outcome from causal equivalence and representation differences.",
        ],
        "experimental_pass": "NOT_CLAIMED",
        "hrl_superiority_claimed": False,
        "causal_equivalence_claimed": False,
    }
    write_json_exclusive(output_path, analysis)
    return analysis


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--public-case", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    run_analysis(args.comparison, args.public_case, args.repo_root, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
