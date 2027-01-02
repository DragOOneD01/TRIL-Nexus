#!/usr/bin/env python3
"""NEXUS-173-C-R2 focused F7 HRL intervention runner.

Runs one public case in control C mode with frozen HRL/Frontier checkpoints,
then invokes the preserved NEXUS-173-C isolated F7 C-vs-D matched replay. It
reports invoked/meaningful/intermediate/final/unresolved contribution levels
without requiring or manufacturing a difference.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from r2_common import (
    b_root,
    ensure_base_sys_path,
    read_json,
    write_json_exclusive,
)

ensure_base_sys_path()
from counterfactual_evaluation import hrl_intervention  # noqa: E402
from native_justification import create_native_runtime  # noqa: E402


def _contribution_assessment(f7_result):
    c_new = (f7_result.get("c_replay") or {}).get("new_provenance_record") or {}
    d_new = (f7_result.get("d_replay") or {}).get("new_provenance_record") or {}
    c_hrl = c_new.get("hrl_participation") or {}
    d_hrl = d_new.get("hrl_participation") or {}
    planner_traces = c_hrl.get("planner_traces") or []
    status = f7_result.get("replay_status")
    hrl_available = bool(f7_result.get("hrl_available"))
    invoked = bool(
        c_hrl.get("called")
        or c_hrl.get("status") == "FROZEN_ACTIVE"
        or planner_traces)
    selected_operation = any(
        (p.get("hrl_decision") == "HRL_SELECTED"
         or p.get("planner_status") == "HRL_SELECTED_OPERATION")
        for p in planner_traces)
    selected_candidate = bool(
        c_hrl.get("selection_used_for_outcome")
        or c_hrl.get("selection_status") == "HRL_SELECTED")
    meaningful_operation = bool(selected_operation or selected_candidate)
    effects = f7_result.get("effects") or {}
    operation_effect = effects.get("operation_selection") or {}
    evidence_effect = effects.get("evidence_acquisition") or {}
    evaluation_effect = effects.get("alternative_evaluation") or {}
    final_selection_effect = effects.get("final_selection") or {}
    outcome_effect = effects.get("decision_outcome") or {}
    intermediate_difference = bool(
        operation_effect.get("different")
        or evaluation_effect.get("same_evaluation_map") is False
        or (evidence_effect.get("c_evidence_considered")
            != evidence_effect.get("d_evidence_considered")))
    final_difference = bool(
        final_selection_effect.get("different")
        or outcome_effect.get("different"))
    if status == "HRL_UNAVAILABLE_IN_C" or not hrl_available:
        causal_status = "HRL_UNAVAILABLE_FAIL_CLOSED"
    elif status == "ERROR":
        causal_status = "INTERVENTION_ERROR"
    elif final_difference or intermediate_difference:
        causal_status = (
            "OBSERVED_DIFFERENCE_IN_ISOLATED_REPLAY_CAUSAL_ATTRIBUTION_"
            "REQUIRES_FURTHER_CONTROL")
    elif invoked and meaningful_operation:
        causal_status = "HRL_MEANINGFUL_OPERATION_NO_OBSERVED_FINAL_DIFFERENCE"
    elif invoked:
        causal_status = (
            "HRL_INVOKED_NO_MEANINGFUL_SELECTION_OR_FINAL_DIFFERENCE_CAUSAL_"
            "CONTRIBUTION_UNRESOLVED")
    else:
        causal_status = "HRL_NOT_INVOKED"
    return {
        "hrl_invoked": invoked,
        "hrl_performed_meaningful_selection_or_operation_choice": meaningful_operation,
        "hrl_observed_intermediate_difference": intermediate_difference,
        "hrl_observed_final_selection_or_outcome_difference": final_difference,
        "hrl_causal_contribution_status": causal_status,
        "hrl_available": hrl_available,
        "c_hrl_participation": copy.deepcopy(c_hrl),
        "d_hrl_participation": copy.deepcopy(d_hrl),
        "planner_trace_count_c": len(planner_traces),
        "c_hrl_selection_status": c_hrl.get("selection_status"),
        "c_hrl_calls_delta": c_hrl.get("calls_delta"),
        "c_outcome": outcome_effect.get("c_outcome"),
        "d_outcome": outcome_effect.get("d_outcome"),
        "c_selected_signature": final_selection_effect.get("c_selected_signature"),
        "d_selected_signature": final_selection_effect.get("d_selected_signature"),
        "c_operations": operation_effect.get("c_operations"),
        "d_operations": operation_effect.get("d_operations"),
        "difference_required_for_success": False,
        "hrl_superiority_claimed": False,
    }


def run_hrl_intervention(public_case_path, repo_root, checkpoints_dir,
                         device, output_path, hrl_seed=174001,
                         required_corroboration=2):
    case = read_json(public_case_path)
    runtime = create_native_runtime(
        repo_root, state_path=None, mode="C", provenance_path=None,
        nexus173b_root=str(b_root()), checkpoints_dir=checkpoints_dir,
        device=device, hrl_seed=hrl_seed,
        required_corroboration=required_corroboration)
    bmod = runtime._base_runtime_module
    bmod.assert_public_payload(case)
    context = case.get("context", "default")
    bootstrap = None
    if case.get("bootstrap_experiences"):
        bootstrap = runtime.bootstrap_from_experiences(
            case["bootstrap_experiences"], context=context, use_hrl=True)
    responses = [runtime.process_observation(
        obs, source_kind=obs.get("source_kind", "public_observation"))
        for obs in (case.get("observations") or [])]
    queries = [runtime.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    records = list((runtime.provenance_store.data.get("records") or {}).values())
    if not records:
        result = {
            "runner_version": "NEXUS-173-C-R2",
            "execution_status": "ERROR",
            "error": "public case produced no recorded native decision provenance",
            "public_execution": {
                "bootstrap": bootstrap,
                "responses": responses,
                "queries": queries,
                "runtime_status": runtime.status_summary(),
            },
            "experimental_pass": "NOT_CLAIMED",
            "hrl_superiority_claimed": False,
        }
        write_json_exclusive(output_path, result)
        return result
    latest_record = records[-1]
    did = latest_record.get("decision_id")
    f7 = hrl_intervention(
        runtime, did, checkpoints_dir=checkpoints_dir, device=device)
    replay_status = f7.get("replay_status")
    if replay_status == "ERROR":
        execution_status = "ERROR"
    elif replay_status == "HRL_UNAVAILABLE_IN_C":
        execution_status = "HRL_UNAVAILABLE"
    elif replay_status == "COMPLETED":
        execution_status = "COMPLETED"
    else:
        execution_status = "INCOMPLETE"
    result = {
        "runner_version": "NEXUS-173-C-R2",
        "execution_status": execution_status,
        "public_case_path": str(Path(public_case_path).resolve()),
        "repo_root": str(Path(repo_root).resolve()),
        "checkpoints_dir": str(Path(checkpoints_dir).resolve()),
        "device": device,
        "public_execution": {
            "bootstrap": bootstrap,
            "responses": responses,
            "queries": queries,
            "runtime_status": runtime.status_summary(),
            "decision_ids": [r.get("decision_id") for r in records],
            "latest_decision_id": did,
            "latest_outcome": latest_record.get("selected_outcome"),
        },
        "contribution_assessment": _contribution_assessment(f7),
        "f7_result": f7,
        "isolation": copy.deepcopy(f7.get("isolation")),
        "difference_required_for_success": False,
        "hrl_superiority_claimed": False,
        "experimental_pass": "NOT_CLAIMED",
    }
    write_json_exclusive(output_path, result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--checkpoints", type=Path, required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--hrl-seed", type=int, default=174001)
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    try:
        result = run_hrl_intervention(
            args.input, args.repo_root, args.checkpoints, args.device,
            args.output, hrl_seed=args.hrl_seed,
            required_corroboration=args.required_corroboration)
        return 0 if result.get("execution_status") in ("COMPLETED", "HRL_UNAVAILABLE") else 1
    except Exception as exc:
        write_json_exclusive(args.output, {
            "runner_version": "NEXUS-173-C-R2",
            "execution_status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "experimental_pass": "NOT_CLAIMED",
            "hrl_superiority_claimed": False,
        })
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
