#!/usr/bin/env python3
"""NEXUS-173-D isolated self-evaluation intervention infrastructure (Part K).

All interventions use isolated runtime copies and public evidence variants.
Original target state/provenance/assessment history is never mutated. New
evaluation modes/operations are compared to verify assessment changes follow
available information rather than labels or scripted category answers.
"""

from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path

from d_common import read_json, write_json_exclusive
from self_evaluation_runtime import SelfEvaluationRuntime


def _run_target_case(case, repo_root, runtime_mode="D", config=None,
                     state_dir=None, evaluation_store_path=None,
                     provenance_path=None):
    state_path = None
    if state_dir is not None:
        state_path = Path(state_dir) / "runtime_state.json"
    runtime = SelfEvaluationRuntime(
        repo_root, state_path=state_path, provenance_path=provenance_path,
        evaluation_store_path=evaluation_store_path,
        runtime_mode=runtime_mode)
    case = copy.deepcopy(case)
    context = case.get("context", "default")
    if case.get("bootstrap_experiences"):
        runtime.bootstrap_from_experiences(
            case["bootstrap_experiences"], context=context, use_hrl=False)
    observations = case.get("observations") or []
    target_index = int(case.get("target_observation_index", len(observations) - 1))
    target_id = None
    for index, obs in enumerate(observations):
        runtime.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation"))
        if index == target_index:
            target_id = runtime._latest_decision_id()
    if target_id is None:
        target_id = runtime._latest_decision_id()
    assessment = runtime.evaluate_decision(
        target_id, "BOTH",
        config=config or runtime.default_config(), persist=True)
    queries = [runtime.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    return runtime, target_id, assessment, queries


def _summary(assessment):
    return {
        "evaluation_id": assessment.get("evaluation_id"),
        "target_decision_id": assessment.get("target_decision_id"),
        "by_mode": {
            mode: {
                "primary_assessment": res.get("epistemic_assessment", {}).get(
                    "primary_assessment"),
                "assessment_codes": res.get("epistemic_assessment", {}).get(
                    "assessment_codes"),
                "deficiency_types": sorted({
                    d.get("deficiency_type")
                    for d in (res.get("identified_deficiencies") or [])}),
                "evidence_considered_ids": (
                    (res.get("evidence_reexamined") or {}).get(
                        "eligible_independent_ids")),
                "duplicate_record_ids": (
                    (res.get("evidence_reexamined") or {}).get(
                        "duplicate_record_ids")),
                "context_mismatch_ids": (
                    (res.get("evidence_reexamined") or {}).get(
                        "context_mismatch_ids")),
                "new_alternatives_count": len(
                    res.get("new_alternatives_generated") or []),
            } for mode, res in (assessment.get("mode_results") or {}).items()
        },
        "read_only_integrity": assessment.get("read_only_integrity"),
    }


def evaluate_variant(base_case, repo_root, variant_case,
                     config=None, control_id="C"):
    cfg = config or {
        "control_id": control_id, "retrieval_only": False,
        "reassess_evidence": True, "explore_alternatives": True,
        "hrl_enabled": False,
    }
    rt_base, target_base, base_assessment, base_queries = _run_target_case(
        base_case, repo_root, runtime_mode="D", config=cfg)
    rt_var, target_var, var_assessment, var_queries = _run_target_case(
        variant_case, repo_root, runtime_mode="D", config=cfg)
    base_summary = _summary(base_assessment)
    var_summary = _summary(var_assessment)
    e1_base = base_summary["by_mode"].get("E1_HISTORICAL")
    e1_var = var_summary["by_mode"].get("E1_HISTORICAL")
    e2_base = base_summary["by_mode"].get("E2_CURRENT")
    e2_var = var_summary["by_mode"].get("E2_CURRENT")
    return {
        "intervention_version": "NEXUS-173-D",
        "base": {
            "target_decision_id": target_base,
            "assessment": base_summary,
            "queries": base_queries,
        },
        "variant": {
            "target_decision_id": target_var,
            "assessment": var_summary,
            "queries": var_queries,
        },
        "historical_assessment_equal": e1_base == e1_var,
        "current_assessment_changed": e2_base != e2_var,
        "historical": {"base": e1_base, "variant": e1_var},
        "current": {"base": e2_base, "variant": e2_var},
        "isolation": {
            "separate_in_memory_runtimes": True,
            "original_input_case_unmodified": True,
            "automatic_reconsideration_triggered": False,
        },
        "note": (
            "Expected sensitivity follows changed current evidence; historical "
            "assessment must not incorporate later evidence."),
        "experimental_pass": "NOT_CLAIMED",
    }


def identical_justification_different_current_evidence(
        public_case, repo_root, variant_later_observations=None,
        remove_later_observation_ids=None, config=None):
    case = copy.deepcopy(public_case)
    target_index = int(case.get("target_observation_index",
                                len(case.get("observations") or []) - 1))
    observations = case.get("observations") or []
    prefix = observations[:target_index + 1]
    later = observations[target_index + 1:]
    if remove_later_observation_ids:
        remove_ids = {str(x) for x in remove_later_observation_ids}
        later = [o for o in later
                 if str(o.get("evidence_id")) not in remove_ids]
    if variant_later_observations is not None:
        later = copy.deepcopy(variant_later_observations)
    variant = copy.deepcopy(case)
    variant["observations"] = prefix + later
    variant["target_observation_index"] = target_index
    return evaluate_variant(case, repo_root, variant, config=config)


def remove_irrelevant_information(public_case, repo_root, observation_ids,
                                  config=None):
    case = copy.deepcopy(public_case)
    remove_ids = {str(x) for x in observation_ids}
    old_obs = case.get("observations") or []
    old_target = int(case.get("target_observation_index", len(old_obs) - 1))
    new_obs = []
    removed_before_target = 0
    for index, obs in enumerate(old_obs):
        if str(obs.get("evidence_id")) in remove_ids:
            if index <= old_target:
                removed_before_target += 1
            continue
        new_obs.append(obs)
    new_target = max(0, old_target - removed_before_target)
    variant = copy.deepcopy(case)
    variant["observations"] = new_obs
    variant["target_observation_index"] = min(new_target, len(new_obs) - 1)
    return evaluate_variant(case, repo_root, variant, config=config)


def cold_reload_self_evaluation_intervention(public_case, repo_root,
                                             config=None):
    with tempfile.TemporaryDirectory(prefix="nexus173d_coldreload_") as tmpdir:
        tmp = Path(tmpdir)
        state_path = tmp / "runtime_state.json"
        prov_path = tmp / "decision_provenance.json"
        eval_path = tmp / "evaluation_assessments.json"
        rt, target_id, assessment, queries = _run_target_case(
            public_case, repo_root, runtime_mode="D", config=config,
            state_dir=tmp, evaluation_store_path=eval_path,
            provenance_path=prov_path)
        eid = assessment["evaluation_id"]
        fresh = SelfEvaluationRuntime(
            repo_root, state_path=state_path, provenance_path=prov_path,
            evaluation_store_path=eval_path, runtime_mode="D")
        fresh.load_state(state_path)
        reloaded = fresh.evaluation_store.get(eid)
        return {
            "intervention_version": "NEXUS-173-D",
            "evaluation_id": eid,
            "target_decision_id": target_id,
            "assessment_store_reloaded": reloaded is not None,
            "reloaded_equal": reloaded == assessment,
            "original_state_path_copied_to_temp": True,
            "original_queries": queries,
            "reloaded_primary": (
                (reloaded or {}).get("epistemic_assessment") or {}).get(
                    "by_mode"),
            "experimental_pass": "NOT_CLAIMED",
        }


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--case-id", default=None)
    parser.add_argument("--mode", choices=("different-current",
                                          "remove-later",
                                          "cold-reload"),
                        default="different-current")
    parser.add_argument("--remove-ids", default="")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    data = read_json(args.input)
    if isinstance(data, dict) and "cases" in data:
        cases = data.get("cases") or []
        if args.case_id:
            matches = [c for c in cases if c.get("case_id") == args.case_id]
            if not matches:
                parser.error(f"case not found: {args.case_id}")
            case = matches[0]
        elif len(cases) == 1:
            case = cases[0]
        else:
            parser.error("--case-id required when input has multiple cases")
    else:
        case = data
    remove_ids = [x.strip() for x in args.remove_ids.split(",") if x.strip()]
    if args.mode == "cold-reload":
        result = cold_reload_self_evaluation_intervention(case, args.repo_root)
    elif args.mode == "remove-later":
        result = identical_justification_different_current_evidence(
            case, args.repo_root, remove_later_observation_ids=remove_ids)
    else:
        result = identical_justification_different_current_evidence(
            case, args.repo_root)
    write_json_exclusive(args.output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
