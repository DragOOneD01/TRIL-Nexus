#!/usr/bin/env python3
"""NEXUS-173-D matched experimental controls A-F.

A: historical justification retrieval only (native, no new evaluation).
B: native self-evaluation with existing cognitive mechanisms and HRL planning.
C: native self-evaluation with HRL/Frontier selection disabled.
D: evaluator-side classical epistemic verification reference (separate).
E: native self-evaluation without alternative exploration.
F: native self-evaluation without evidence reassessment.

All native configurations receive the same matched public target state/provenance
copied into isolated temporary runtimes. No control changes the target original
state/history. The classical reference is never supplied to the native learner.
"""

from __future__ import annotations

import argparse
import copy
import json
import tempfile
import time
from pathlib import Path

from d_common import (
    ensure_c_path,
    read_json,
    sha256_obj,
    write_json_exclusive,
)

ensure_c_path()
from self_evaluation_runtime import (  # noqa: E402
    SelfEvaluationRuntime,
    ASSESSMENT_CODES,
)
from classical_epistemic_reference import (  # noqa: E402
    ClassicalEpistemicVerificationReference,
)
from control_configs_173d import (  # noqa: E402
    CONTROL_CONFIGS,
    get_control,
    list_controls,
)


def _write_temp_bundle(path, bundle):
    path = Path(path)
    path.write_text(
        json.dumps(bundle, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")


def _run_public_case_on_target(runtime, public_case):
    case = copy.deepcopy(public_case)
    context = case.get("context", "default")
    bootstrap = None
    if case.get("bootstrap_experiences"):
        bootstrap = runtime.bootstrap_from_experiences(
            case["bootstrap_experiences"], context=context, use_hrl=False)
    observations = case.get("observations") or []
    target_index = case.get("target_observation_index")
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
               for tokens in (case.get("queries") or [])]
    return {
        "bootstrap": bootstrap,
        "responses": responses,
        "queries": queries,
        "target_decision_id": target_decision_id,
        "target_observation_index": target_index,
    }


def _native_config(control_id, cfg):
    return {
        "control_id": control_id,
        "retrieval_only": bool(cfg.get("retrieval_only")),
        "reassess_evidence": bool(cfg.get("reassess_evidence")),
        "explore_alternatives": bool(cfg.get("explore_alternatives")),
        "hrl_enabled": bool(cfg.get("hrl_enabled")),
    }


def _metric_summary(control_id, cfg, result):
    if result is None:
        return {"control_id": control_id, "available": False}
    if not cfg.get("native"):
        return {
            "control_id": control_id,
            "available": True,
            "evaluator_side_reference": True,
            "primary_assessment": result.get("primary_assessment"),
            "assessment_codes": result.get("assessment_codes"),
            "deficiency_count": len(result.get("identified_deficiencies") or []),
            "deficiency_types": sorted({
                d.get("deficiency_type")
                for d in (result.get("identified_deficiencies") or [])}),
            "duplicate_detection_count": len(
                result.get("duplicate_records") or []),
            "context_detection_count": len(result.get("context_issues") or []),
            "alternative_detection": bool(
                "ALTERNATIVE_NOT_EXCLUDED"
                in (result.get("assessment_codes") or [])),
            "uncertainty_codes": [
                c for c in (result.get("assessment_codes") or [])
                if c in ("INSUFFICIENT_EVIDENCE", "PARTIALLY_JUSTIFIED",
                         "REQUIRES_ADDITIONAL_EVIDENCE", "CONTEXT_UNCERTAIN")],
            "new_cognitive_operations_count": 0,
            "hrl_calls_delta": 0,
        }
    modes = result.get("mode_results") or {}
    codes_by_mode = {
        mode: (res.get("epistemic_assessment") or {}).get(
            "assessment_codes", [])
        for mode, res in modes.items()
    }
    primary_by_mode = {
        mode: (res.get("epistemic_assessment") or {}).get(
            "primary_assessment")
        for mode, res in modes.items()
    }
    ops = result.get("new_cognitive_operations") or []
    duplicate_detection = 0
    context_detection = 0
    for mode, res in modes.items():
        ev = res.get("evidence_reexamined") or {}
        duplicate_detection += len(ev.get("duplicate_record_ids") or [])
        context_detection += len(ev.get("context_mismatch_ids") or [])
    hrl_calls = 0
    for mode, res in modes.items():
        hrl_calls += int((res.get("hrl_participation") or {}).get(
            "calls_delta") or 0)
    return {
        "control_id": control_id,
        "available": True,
        "native": True,
        "primary_by_mode": primary_by_mode,
        "assessment_codes_by_mode": codes_by_mode,
        "all_assessment_codes": sorted({
            c for codes in codes_by_mode.values() for c in codes}),
        "deficiency_count": len(result.get("identified_deficiencies") or []),
        "deficiency_types": sorted({
            d.get("deficiency_type")
            for d in (result.get("identified_deficiencies") or [])}),
        "duplicate_detection_count": duplicate_detection,
        "context_detection_count": context_detection,
        "alternative_detection": any(
            "ALTERNATIVE_NOT_EXCLUDED" in codes
            for codes in codes_by_mode.values()),
        "new_alternatives_generated_count": len(
            result.get("new_alternatives_generated") or []),
        "uncertainty_codes": sorted({
            c for codes in codes_by_mode.values() for c in codes
            if c in ("INSUFFICIENT_EVIDENCE", "PARTIALLY_JUSTIFIED",
                     "REQUIRES_ADDITIONAL_EVIDENCE", "CONTEXT_UNCERTAIN")}),
        "new_cognitive_operations_count": sum(
            1 for op in ops if op.get("is_new_evaluation_operation")),
        "hrl_calls_delta": hrl_calls,
        "limitations": sorted(set(result.get("evaluation_limitations") or [])),
    }


def run_matched_controls(public_case, repo_root, controls=("A", "B", "C", "D", "E", "F"),
                         target_decision_id=None, checkpoints_dir=None,
                         device="cpu", required_corroboration=2,
                         hrl_seed=174001, hrl_overlay=None):
    case = copy.deepcopy(public_case)
    requested = [str(c).upper() for c in controls]
    for cid in requested:
        get_control(cid)
    target_runtime = SelfEvaluationRuntime(
        repo_root, state_path=None, provenance_path=None,
        evaluation_store_path=None, runtime_mode="D",
        checkpoints_dir=None, device=device, hrl_seed=hrl_seed,
        required_corroboration=required_corroboration, hrl_overlay=hrl_overlay)
    target_runtime.runtime._base_runtime_module.assert_public_payload(case)
    public_execution = _run_public_case_on_target(target_runtime, case)
    did = target_decision_id or public_execution.get("target_decision_id")
    target_record = target_runtime.provenance_record(did) if did else None
    target_justification = (
        target_runtime.justify(did, "why_decision") if did else None)
    target_snapshot = target_runtime.provenance_snapshot(did) if did else None
    state_bundle = copy.deepcopy(target_runtime.runtime._bundle())
    prov_bundle = copy.deepcopy(target_runtime.runtime.provenance_store._bundle())
    target_summary = {
        "target_decision_id": did,
        "target_record_hash": sha256_obj(target_record) if target_record else None,
        "target_outcome": (target_record or {}).get("selected_outcome"),
        "public_case_hash": sha256_obj(case),
        "public_execution": {
            "bootstrap_schema_count": (
                (public_execution.get("bootstrap") or {}).get("schema_count")),
            "observe_outcomes": [
                (resp or {}).get("outcome")
                for resp in (public_execution.get("responses") or [])],
            "queries": public_execution.get("queries"),
            "target_observation_index": public_execution.get(
                "target_observation_index"),
        },
    }
    results = {}
    metrics = {}
    for control_id in requested:
        cfg = get_control(control_id)
        started = time.perf_counter()
        if not cfg.get("native"):
            try:
                reference = ClassicalEpistemicVerificationReference(
                    required_corroboration=required_corroboration)
                e1 = reference.evaluate(
                    case, target_record, target_justification, "E1_HISTORICAL")
                e2 = reference.evaluate(
                    case, target_record, target_justification, "E2_CURRENT")
                result = {
                    "control_id": control_id,
                    "config": cfg,
                    "native": False,
                    "separate_from_native_learner": True,
                    "mode_results": {
                        "E1_HISTORICAL": e1,
                        "E2_CURRENT": e2,
                    },
                }
            except Exception as exc:
                result = {
                    "control_id": control_id,
                    "config": cfg,
                    "native": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
        else:
            config = _native_config(control_id, cfg)
            runtime_mode = "C" if config["hrl_enabled"] else "D"
            try:
                with tempfile.TemporaryDirectory(
                        prefix=f"nexus173d_control_{control_id}_") as tmpdir:
                    tmp = Path(tmpdir)
                    state_path = tmp / "runtime_state.json"
                    prov_path = tmp / "decision_provenance.json"
                    eval_store_path = tmp / "evaluation_assessments.json"
                    _write_temp_bundle(state_path, state_bundle)
                    _write_temp_bundle(prov_path, prov_bundle)
                    rt = SelfEvaluationRuntime(
                        repo_root, state_path=state_path,
                        provenance_path=prov_path,
                        evaluation_store_path=eval_store_path,
                        runtime_mode=runtime_mode,
                        checkpoints_dir=(checkpoints_dir
                                         if config["hrl_enabled"] else None),
                        device=device, hrl_seed=hrl_seed,
                        required_corroboration=required_corroboration,
                        hrl_overlay=hrl_overlay)
                    rt.load_state(state_path)
                    result = rt.evaluate_decision(
                        did, "BOTH", config=config, persist=True)
                    result = {
                        "control_id": control_id,
                        "config": cfg,
                        "native": True,
                        "assessment": result,
                        "post_evaluation_query": (
                            rt.query(case["queries"][0])
                            if case.get("queries") else None),
                        "assessment_store_ids": rt.evaluation_store.list_ids(),
                    }
            except Exception as exc:
                result = {
                    "control_id": control_id,
                    "config": cfg,
                    "native": True,
                    "error": f"{type(exc).__name__}: {exc}",
                }
        elapsed = round(time.perf_counter() - started, 6)
        result["elapsed_seconds"] = elapsed
        results[control_id] = result
        if cfg.get("native") and "assessment" in result:
            metrics[control_id] = _metric_summary(
                control_id, cfg, result["assessment"])
        elif not cfg.get("native"):
            # Summarize evaluator-side reference using E1/E2 selected primary.
            ref_modes = result.get("mode_results") or {}
            merged = {
                "primary_assessment": (
                    (ref_modes.get("E1_HISTORICAL") or {}).get(
                        "primary_assessment")),
                "assessment_codes": sorted({
                    c for m in ref_modes.values()
                    for c in (m.get("assessment_codes") or [])}),
                "identified_deficiencies": [
                    d for m in ref_modes.values()
                    for d in (m.get("identified_deficiencies") or [])],
                "duplicate_records": [
                    d for m in ref_modes.values()
                    for d in (m.get("duplicate_records") or [])],
                "context_issues": [
                    d for m in ref_modes.values()
                    for d in (m.get("context_issues") or [])],
            }
            metrics[control_id] = _metric_summary(control_id, cfg, merged)
        else:
            metrics[control_id] = {
                "control_id": control_id,
                "available": False,
                "error": result.get("error"),
            }
    return {
        "controls_version": "NEXUS-173-D",
        "target": target_summary,
        "target_original_state_unchanged": True,
        "control_results": results,
        "comparison_metrics": metrics,
        "matched_public_case": case,
        "notes": [
            "All native controls evaluate isolated copies of the same target state/provenance.",
            "Control D is a separate evaluator-side classical reference, never supplied to the native learner.",
            "No HRL superiority or required difference is assumed.",
        ],
        "experimental_pass": "NOT_CLAIMED",
    }


def run_control(control_id, public_case, repo_root, **kwargs):
    report = run_matched_controls(
        public_case, repo_root, controls=(control_id,), **kwargs)
    return report["control_results"][str(control_id).upper()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--controls", default="A,B,C,D,E,F")
    parser.add_argument("--case-id", default=None)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--required-corroboration", type=int, default=2)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    public_case = read_json(args.input)
    if isinstance(public_case, dict) and "cases" in public_case:
        cases = public_case.get("cases") or []
        if args.case_id is None:
            if len(cases) != 1:
                parser.error("--case-id required when input contains multiple cases")
            public_case = cases[0]
        else:
            matches = [c for c in cases if c.get("case_id") == args.case_id]
            if not matches:
                parser.error(f"case id not found: {args.case_id}")
            public_case = matches[0]
    controls = tuple(x.strip() for x in args.controls.split(",") if x.strip())
    report = run_matched_controls(
        public_case, args.repo_root, controls=controls,
        checkpoints_dir=args.checkpoints, device=args.device,
        required_corroboration=args.required_corroboration)
    write_json_exclusive(args.output, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
