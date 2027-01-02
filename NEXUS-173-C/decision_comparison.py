#!/usr/bin/env python3
"""NEXUS-173-C decision comparison infrastructure for controls A-F.

This evaluator-side module compares matched public evidence across the existing
NEXUS-173-B controls without assuming that different labels imply different
cognitive mechanisms. Classification factors are derived from recorded traces.
Classical reference E remains separate from the native learner and is never
imported by the native reconsideration/provenance runtime.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import sys
from pathlib import Path

from instrumented_runtime import (
    InstrumentedReconsiderationRuntime,
    load_173b_module,
    resolve_173b_root,
)
from native_justification import create_native_runtime

CONTROL_IDS = ("A", "B", "C", "D", "E", "F")
_SUPPORT_CACHE = {}


def _load_b_controls(nexus173b_root):
    root = Path(nexus173b_root).resolve()
    key = str(root)
    cached = _SUPPORT_CACHE.get(key)
    if cached is not None:
        return cached
    root_s = str(root)
    added = False
    if root_s not in sys.path:
        sys.path.insert(0, root_s)
        added = True
    controls_path = root / "controls.py"
    if not controls_path.is_file():
        raise RuntimeError(f"NEXUS-173-B controls source missing: {controls_path}")
    module_name = "_nexus173c_b_controls"
    spec = importlib.util.spec_from_file_location(module_name, str(controls_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load NEXUS-173-B controls: {controls_path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    # Keep B root on sys.path for its plain module dependencies while this
    # evaluator-side comparison module operates. Native runtime code does not
    # import this module.
    cached = {"controls": mod, "root": root, "added_path": added}
    _SUPPORT_CACHE[key] = cached
    return cached


def list_control_configs(repo_root, nexus173b_root=None):
    root = resolve_173b_root(nexus173b_root, repo_root)
    support = _load_b_controls(root)
    return support["controls"].list_controls()


def get_control_config(control_id, repo_root, nexus173b_root=None):
    root = resolve_173b_root(nexus173b_root, repo_root)
    support = _load_b_controls(root)
    return support["controls"].get_control(control_id)


def _valid_evidence_ids(provenance_record):
    if not provenance_record:
        return []
    refs = provenance_record.get("provenance_references") or {}
    return sorted(str(x) for x in (refs.get("evidence_ids") or []))


def _signature_support_map_from_native(provenance_record):
    result = {}
    if not provenance_record:
        return result
    for alt in provenance_record.get("evaluated_alternatives") or []:
        sig = alt.get("signature")
        if sig:
            result[str(sig)] = {
                "support_count": alt.get("support_count"),
                "contradiction_count": alt.get("contradiction_count"),
                "candidate_id": alt.get("candidate_id"),
                "selected": alt.get("selected"),
                "full_verifier_status": alt.get("full_verifier_status"),
            }
    return result


def _signature_support_map_from_reference(reference_result):
    result = {}
    for ev in reference_result.get("evaluations") or []:
        sig = ev.get("signature")
        if sig:
            result[str(sig)] = {
                "support_count": ev.get("support_count"),
                "contradiction_count": ev.get("contradiction_count"),
                "selected": sig == reference_result.get("selected_signature"),
            }
    return result


def comparable_view_from_provenance(provenance_record, control_config):
    if provenance_record is None:
        return None
    outcome = provenance_record.get("selected_outcome")
    policy = provenance_record.get("deterministic_policy_participation") or {}
    selection = policy.get("selection") or {}
    uncertainty = provenance_record.get("remaining_uncertainty") or {}
    excluded = []
    for item in provenance_record.get("excluded_evidence") or []:
        excluded.append({
            "evidence_id": item.get("evidence_id"),
            "evidence_digest": item.get("evidence_digest"),
            "context_key": item.get("context_key"),
            "reason": item.get("reason"),
        })
    acceptance_exclusion = {
        "evidence_considered_ids": _valid_evidence_ids(provenance_record),
        "excluded": excluded,
        "supporting_evidence_ids": [
            e.get("evidence_id")
            for e in (provenance_record.get("supporting_evidence") or [])],
        "contradictory_evidence_ids": [
            e.get("evidence_id")
            for e in (provenance_record.get("contradictory_evidence") or [])],
    }
    return {
        "control_id": control_config.get("runtime_mode") if isinstance(control_config, dict) else None,
        "control_name": control_config.get("name") if isinstance(control_config, dict) else None,
        "mechanism_class": "native",
        "decision_id": provenance_record.get("decision_id"),
        "decision_type": (provenance_record.get("objective") or {}).get("type"),
        "final_outcome": outcome,
        "reason": policy.get("outcome_mapping_reason"),
        "evidence_considered": _valid_evidence_ids(provenance_record),
        "evidence_acceptance_exclusion": acceptance_exclusion,
        "alternative_hypotheses": [
            {
                "candidate_id": alt.get("candidate_id"),
                "signature": alt.get("signature"),
                "source": alt.get("source"),
                "support_count": alt.get("support_count"),
                "contradiction_count": alt.get("contradiction_count"),
                "selected": alt.get("selected"),
            }
            for alt in (provenance_record.get("evaluated_alternatives") or [])
        ],
        "verification_operations": [
            {
                "candidate_id": v.get("candidate_id"),
                "signature": v.get("signature"),
                "support_count": v.get("support_count"),
                "contradiction_count": v.get("contradiction_count"),
                "full_verifier_status": v.get("full_verifier_status"),
                "relations": v.get("relations"),
            }
            for v in (provenance_record.get("verification_results") or [])
        ],
        "decision_conditions": {
            "policy_parameters": policy.get("policy_parameters"),
            "selection": selection,
            "selection_status": selection.get("selection_status"),
            "assessment_counts": uncertainty.get("assessment_counts"),
            "evidence_support_counts": uncertainty.get("evidence_support_counts"),
            "evidence_need": policy.get("evidence_need") or uncertainty.get("evidence_need"),
        },
        "actual_hrl_involvement": copy.deepcopy(
            provenance_record.get("hrl_participation") or {}),
        "actual_deterministic_policy_involvement": {
            "participated": policy.get("participated"),
            "policy_id": policy.get("policy_id"),
            "version": policy.get("version"),
            "outcome": policy.get("outcome"),
        },
        "commitment_changes": copy.deepcopy(
            provenance_record.get("commitment_changes") or {}),
        "uncertainty": copy.deepcopy(uncertainty),
        "decision_mechanisms": copy.deepcopy(
            provenance_record.get("decision_mechanisms") or []),
        "provenance_status": provenance_record.get("provenance_completeness"),
    }


def comparable_view_from_classical(reference_result, control_config):
    return {
        "control_id": "E",
        "control_name": (control_config or {}).get("name"),
        "mechanism_class": "evaluator_side_classical_reference",
        "decision_id": None,
        "decision_type": "classical_truth_maintenance_reference",
        "final_outcome": reference_result.get("outcome"),
        "reason": reference_result.get("reason"),
        "evidence_considered": sorted({
            str(d.get("evidence_id"))
            for d in (reference_result.get("evidence_dispositions") or [])
            if d.get("disposition") == "VALID_STRUCTURAL"
            and d.get("evidence_id") is not None
        }),
        "evidence_acceptance_exclusion": {
            "evidence_considered_ids": sorted({
                str(d.get("evidence_id"))
                for d in (reference_result.get("evidence_dispositions") or [])
                if d.get("disposition") == "VALID_STRUCTURAL"
                and d.get("evidence_id") is not None
            }),
            "excluded": [
                {
                    "evidence_id": d.get("evidence_id"),
                    "context_key": d.get("context_key"),
                    "reason": d.get("disposition"),
                }
                for d in (reference_result.get("evidence_dispositions") or [])
                if d.get("disposition") != "VALID_STRUCTURAL"
            ],
            "supporting_evidence_ids": sorted({
                str(eid)
                for ev in (reference_result.get("evaluations") or [])
                if ev.get("signature") == reference_result.get("selected_signature")
                for eid in (ev.get("support_evidence_ids") or [])
            }),
            "contradictory_evidence_ids": sorted({
                str(eid)
                for ev in (reference_result.get("evaluations") or [])
                if ev.get("signature") == reference_result.get("selected_signature")
                for eid in (ev.get("contradiction_evidence_ids") or [])
            }),
        },
        "alternative_hypotheses": [
            {
                "candidate_id": None,
                "signature": ev.get("signature"),
                "support_count": ev.get("support_count"),
                "contradiction_count": ev.get("contradiction_count"),
                "selected": ev.get("signature") == reference_result.get("selected_signature"),
            }
            for ev in (reference_result.get("evaluations") or [])
        ],
        "verification_operations": [
            {
                "signature": ev.get("signature"),
                "support_count": ev.get("support_count"),
                "contradiction_count": ev.get("contradiction_count"),
                "support_evidence_ids": ev.get("support_evidence_ids"),
                "contradiction_evidence_ids": ev.get("contradiction_evidence_ids"),
            }
            for ev in (reference_result.get("evaluations") or [])
        ],
        "decision_conditions": {
            "corroboration_threshold": reference_result.get("corroboration_threshold"),
            "max_support_count": reference_result.get("max_support_count"),
            "valid_evidence_count": reference_result.get("valid_evidence_count"),
        },
        "actual_hrl_involvement": {
            "enabled": False, "called": False, "calls_delta": 0,
            "participation": "NOT_APPLICABLE_CLASSICAL_REFERENCE",
        },
        "actual_deterministic_policy_involvement": {
            "participated": True,
            "policy_id": "classical_truth_maintenance_reference",
            "version": reference_result.get("reference_version"),
            "outcome": reference_result.get("outcome"),
        },
        "commitment_changes": {
            "changed": reference_result.get("outcome") in ("REVISE", "RETRACT"),
            "outcome": reference_result.get("outcome"),
        },
        "uncertainty": {
            "reason": reference_result.get("reason"),
            "evidence_need": reference_result.get("evidence_need") or [],
            "max_support_count": reference_result.get("max_support_count"),
        },
        "decision_mechanisms": [{
            "mechanism_id": "classical_truth_maintenance_reference",
            "role": "EVALUATOR_SIDE_REFERENCE",
            "participated": True,
            "causal_status": "NOT_APPLICABLE_SEPARATE_REFERENCE",
        }],
        "provenance_status": "NOT_NATIVE_LEARNER_PROVENANCE",
        "separate_from_native_learner": True,
    }


def comparable_view_from_baseline(control_id, control_config, result):
    """Comparable view for A/B/F controls without a reconsideration decision."""
    responses = result.get("responses") or []
    conflict_ids = []
    for response in responses:
        if response.get("conflict_id"):
            conflict_ids.append(response.get("conflict_id"))
    return {
        "control_id": control_id,
        "control_name": (control_config or {}).get("name"),
        "mechanism_class": "native_baseline_or_control",
        "decision_id": None,
        "decision_type": "no_reconsideration_decision_in_this_control",
        "final_outcome": None,
        "reason": "control_does_not_run_reconsideration_policy",
        "evidence_considered": [],
        "evidence_acceptance_exclusion": {
            "note": "baseline/control responses do not produce reconsideration provenance",
        },
        "alternative_hypotheses": [],
        "verification_operations": [],
        "decision_conditions": {
            "control_mode": (control_config or {}).get("runtime_mode"),
            "conflict_ids": conflict_ids,
            "bootstrap_performed": bool(result.get("bootstrap")),
        },
        "actual_hrl_involvement": {
            "enabled": bool((control_config or {}).get("hrl_enabled")),
            "called": False,
            "calls_delta": 0,
            "participation": "NOT_ACTIVE_IN_THIS_CONTROL",
        },
        "actual_deterministic_policy_involvement": {
            "participated": True,
            "policy_id": "NEXUS-173-B baseline/control runtime",
            "outcome": None,
        },
        "commitment_changes": {
            "changed": None,
            "note": "No reconsideration decision; see native responses/queries for observed commitment state.",
        },
        "uncertainty": {
            "note": "No reconsideration decision provenance exists for this control.",
        },
        "decision_mechanisms": [],
        "provenance_status": "NO_RECONSIDERATION_DECISION",
    }


def _run_instrumented_native_control(control_id, public_case, repo_root,
                                    checkpoints_dir=None, device="cpu",
                                    required_corroboration=2,
                                    use_hrl_bootstrap=None,
                                    hrl_overlay=None, hrl_seed=174001,
                                    nexus173b_root=None):
    root = resolve_173b_root(nexus173b_root, repo_root)
    support = _load_b_controls(root)
    cfg = support["controls"].get_control(control_id)
    if not cfg.get("native"):
        raise ValueError(f"control {control_id} is not a native learner control")
    runtime = create_native_runtime(
        repo_root, state_path=None, mode=cfg["runtime_mode"],
        provenance_path=None, nexus173b_root=root,
        checkpoints_dir=checkpoints_dir, device=device,
        hrl_seed=hrl_seed, required_corroboration=required_corroboration,
        hrl_overlay=hrl_overlay)
    case = copy.deepcopy(public_case)
    bootstrap = case.get("bootstrap_experiences") or []
    context = case.get("context", "default")
    bootstrap_result = None
    prior_schemas = []
    prior_contexts = []
    if bootstrap:
        use_hrl = use_hrl_bootstrap
        if use_hrl is None:
            use_hrl = (control_id.upper() == "C")
        else:
            use_hrl = bool(use_hrl) and bool(cfg.get("hrl_enabled"))
        bootstrap_result = runtime.bootstrap_from_experiences(
            bootstrap, context=context, use_hrl=use_hrl)
        bmod = runtime._base_runtime_module
        for schema in runtime.r12.schemas.values():
            hyp = bmod.schema_to_hypothesis(schema)
            prior_schemas.append({
                "schema": hyp,
                "signature": bmod.hypothesis_signature(hyp),
                "schema_key": bmod.schema_key_str(runtime.r12_mod, schema),
            })
        for key, ctxs in (runtime.state.get("commitment_contexts") or {}).items():
            prior_contexts.extend(str(x) for x in ctxs)
        prior_contexts = sorted(set(prior_contexts) or {context})
    responses = []
    for obs in case.get("observations") or []:
        responses.append(runtime.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation")))
    queries = [runtime.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    provenance_records = list(
        (runtime.provenance_store.data.get("records") or {}).values())
    last_decision = provenance_records[-1] if provenance_records else None
    view = comparable_view_from_provenance(last_decision, cfg)
    if view is None:
        view = comparable_view_from_baseline(control_id, cfg, {
            "responses": responses, "bootstrap": bootstrap_result,
        })
    view["control_id"] = control_id
    view["control_name"] = cfg.get("name")
    view["hrl_config_enabled"] = bool(cfg.get("hrl_enabled"))
    view["bootstrap_schemas"] = prior_schemas
    view["bootstrap_contexts"] = prior_contexts
    return {
        "control_id": control_id,
        "control_config": cfg,
        "native": True,
        "execution_status": "COMPLETED",
        "bootstrap": bootstrap_result,
        "bootstrap_prior_schemas": prior_schemas,
        "bootstrap_prior_contexts": prior_contexts,
        "responses": responses,
        "queries": queries,
        "provenance_records": provenance_records,
        "last_decision_provenance": last_decision,
        "comparable": view,
        "runtime_status": runtime.status_summary(),
        "instrumentation_error": runtime.last_instrumentation_error,
        "instrumentation_seconds_total": round(runtime.instrumentation_seconds_total, 9),
    }


def _derive_prior_for_reference(native_results):
    """Use public bootstrap-derived prior schema for evaluator-side reference E."""
    candidates = []
    for control_id in ("D", "C", "A", "B", "F"):
        result = native_results.get(control_id)
        if not result or result.get("execution_status") != "COMPLETED":
            continue
        schemas = result.get("bootstrap_prior_schemas") or []
        if len(schemas) == 1:
            candidates.append((control_id, schemas[0], result))
    if not candidates:
        return None, None, {
            "status": "UNAVAILABLE_UNIQUE_BOOTSTRAP_PRIOR_SCHEMA",
            "reason": "no native control produced exactly one public bootstrap-derived prior schema",
        }
    # Prefer D (no HRL), then C, then others; all used the same public bootstrap.
    chosen = candidates[0]
    return chosen[1]["schema"], chosen[2].get("bootstrap_prior_contexts") or ["default"], {
        "status": "DERIVED_FROM_NATIVE_PUBLIC_BOOTSTRAP",
        "source_control": chosen[0],
        "note": "Reference E is evaluator-side and receives only the public bootstrap-derived prior schema/context, not hidden learner state.",
    }


def _signature_map_equal(left, right):
    left_keys = set(left)
    right_keys = set(right)
    common = left_keys & right_keys
    if not common:
        return False, {"common_candidates": 0, "only_left": sorted(left_keys),
                       "only_right": sorted(right_keys)}
    mismatches = []
    for key in sorted(common):
        litem = left[key]
        ritem = right[key]
        if (litem.get("support_count") != ritem.get("support_count")
                or litem.get("contradiction_count") != ritem.get("contradiction_count")):
            mismatches.append({
                "signature": key,
                "left": {k: litem.get(k) for k in ("support_count", "contradiction_count")},
                "right": {k: ritem.get(k) for k in ("support_count", "contradiction_count")},
            })
    return not mismatches and left_keys == right_keys, {
        "common_candidates": len(common),
        "only_left": sorted(left_keys - right_keys),
        "only_right": sorted(right_keys - left_keys),
        "mismatches": mismatches,
    }


def classify_agreement(comparable_views, native_results=None):
    """Classify why mechanisms agree/disagree from actual recorded traces."""
    views = {cid: view for cid, view in comparable_views.items() if view}
    central_ids = [cid for cid in ("C", "D", "E") if cid in views]
    outcomes = {cid: views[cid].get("final_outcome") for cid in central_ids}
    errors = {
        cid: (native_results or {}).get(cid, {}).get("error")
        for cid in ("C", "D")
        if (native_results or {}).get(cid, {}).get("execution_status") == "ERROR"
    }
    all_agree = bool(outcomes) and all(
        v is not None for v in outcomes.values()) and len(set(outcomes.values())) == 1
    factors = {
        "identical_evidence": None,
        "identical_verification_constraints": None,
        "uniquely_admissible_conclusion": None,
        "shared_native_outcome_policy_c_d": None,
        "functionally_equivalent_outcome_policy_pattern": None,
        "functionally_equivalent_operations": None,
        "distinct_mechanisms_converging": None,
        "structural_redundancy_of_hrl": None,
        "insufficient_evidence_to_distinguish_mechanisms": None,
    }
    details = {}
    supported = []
    not_distinguishable = []
    notes = []

    native_ids = [cid for cid in ("C", "D") if cid in views]
    evidence_sets = {
        cid: tuple(sorted(str(x) for x in (views[cid].get("evidence_considered") or [])))
        for cid in central_ids
    }
    details["evidence_sets"] = {cid: list(v) for cid, v in evidence_sets.items()}
    if len(set(evidence_sets.values())) == 1 and evidence_sets:
        factors["identical_evidence"] = True
        supported.append("IDENTICAL_PUBLIC_EVIDENCE_CONSIDERED")
        details["identical_evidence"] = {
            "evidence_ids": list(next(iter(evidence_sets.values()))),
        }
    else:
        factors["identical_evidence"] = False
        details["identical_evidence"] = {
            "different_sets": {cid: list(v) for cid, v in evidence_sets.items()},
        }

    native_sig_maps = {
        cid: _signature_support_map_from_native(
            (native_results or {}).get(cid, {}).get("last_decision_provenance"))
        for cid in native_ids
    }
    reference_map = (
        _signature_support_map_from_reference(
            (native_results or {}).get("E", {}).get("reference_result") or {})
        if "E" in views else None
    )
    if len(native_ids) == 2 and native_sig_maps["C"] and native_sig_maps["D"]:
        equal, info = _signature_map_equal(
            native_sig_maps["C"], native_sig_maps["D"])
        factors["identical_verification_constraints"] = bool(equal)
        details["native_c_d_verification_constraints"] = info
        if equal:
            supported.append("IDENTICAL_VERIFICATION_CONSTRAINTS_C_D")
    if "E" in views and reference_map is not None:
        comparisons = {}
        for cid in native_ids:
            if native_sig_maps.get(cid):
                equal, info = _signature_map_equal(native_sig_maps[cid], reference_map)
                comparisons[cid] = {"equal": equal, "detail": info}
        all_native_match_reference = bool(comparisons) and all(
            item["equal"] for item in comparisons.values())
        details["native_vs_reference_verification_constraints"] = comparisons
        if all_native_match_reference:
            factors["identical_verification_constraints"] = True
            supported.append("IDENTICAL_VERIFICATION_CONSTRAINTS_NATIVE_AND_REFERENCE")
        elif factors["identical_verification_constraints"] is None:
            factors["identical_verification_constraints"] = False

    # Unique admissible conclusion from actual selection statuses/top counts.
    unique_flags = {}
    for cid in native_ids:
        decision = (native_results or {}).get(cid, {}).get("last_decision_provenance")
        if decision:
            selection = ((decision.get("deterministic_policy_participation") or {})
                         .get("selection") or {})
            status = selection.get("selection_status")
            unique_flags[cid] = status in (
                "UNIQUE_MAX_EVIDENCE_SUPPORT",
                "HRL_SELECTED",
            )
        else:
            unique_flags[cid] = None
    if "E" in views:
        ref = (native_results or {}).get("E", {}).get("reference_result") or {}
        evals = ref.get("evaluations") or []
        if ref.get("outcome") is None:
            unique_flags["E"] = None
        else:
            max_support = ref.get("max_support_count") or 0
            top_count = len([ev for ev in evals
                             if ev.get("support_count") == max_support and max_support > 0])
            unique_flags["E"] = (top_count == 1 and ref.get("selected_signature") is not None)
    details["unique_admissible_flags"] = unique_flags
    if unique_flags and all(v is True for v in unique_flags.values()):
        factors["uniquely_admissible_conclusion"] = True
        supported.append("UNIQUELY_ADMISSIBLE_CONCLUSION_UNDER_RECORDED_EVIDENCE")
    else:
        factors["uniquely_admissible_conclusion"] = False

    if all_agree and "C" in views and "D" in views:
        factors["shared_native_outcome_policy_c_d"] = True
        supported.append("SHARED_NATIVE_OUTCOME_POLICY_C_D")
    elif outcomes:
        factors["shared_native_outcome_policy_c_d"] = (
            all_agree if "C" in views and "D" in views else None)

    if all_agree:
        if "E" in views and len(native_ids) >= 1:
            factors["functionally_equivalent_outcome_policy_pattern"] = True
            supported.append("FUNCTIONALLY_EQUIVALENT_OUTCOME_PATTERN_NATIVE_AND_REFERENCE")
            factors["distinct_mechanisms_converging"] = True
            supported.append("DISTINCT_IMPLEMENTATIONS_NATIVE_R12_AND_CLASSICAL_REFERENCE")
        elif len(native_ids) >= 2:
            factors["functionally_equivalent_outcome_policy_pattern"] = True
    else:
        factors["functionally_equivalent_outcome_policy_pattern"] = False
        supported.append("OUTCOME_DISAGREEMENT_OR_NON_COMPARABLE_TRACE")
        details["outcomes"] = outcomes

    if "E" in views and native_ids and all_agree:
        factors["distinct_mechanisms_converging"] = True

    # Operations/verification structure. Only mark when actual evaluation maps
    # and evidence/support relations are recorded and equal.
    ops_equal = factors["identical_verification_constraints"] is True
    factors["functionally_equivalent_operations"] = bool(ops_equal and all_agree)
    if factors["functionally_equivalent_operations"]:
        supported.append("FUNCTIONALLY_EQUIVALENT_OPERATION_RESULTS")

    # HRL structural redundancy / distinguishability from C actual trace.
    if "C" in views:
        c_view = views["C"]
        c_hrl = c_view.get("actual_hrl_involvement") or {}
        called = bool(c_hrl.get("called"))
        selection_used = bool(c_hrl.get("selection_used_for_outcome"))
        calls_delta = int(c_hrl.get("calls_delta") or 0)
        details["hrl_actual"] = {
            "called": called,
            "calls_delta": calls_delta,
            "selection_used_for_outcome": selection_used,
            "status": c_hrl.get("status"),
            "selection_status": c_hrl.get("selection_status"),
            "causal_status": c_hrl.get("causal_status"),
        }
        if not called and not selection_used:
            factors["structural_redundancy_of_hrl"] = True
            supported.append("HRL_NOT_CALLED_FOR_THIS_DECISION_NO_HRL_CONTRIBUTION_OBSERVED")
        elif selection_used:
            factors["structural_redundancy_of_hrl"] = False
        else:
            factors["structural_redundancy_of_hrl"] = None
            notes.append("HRL was called but did not uniquely select the outcome.")
    else:
        details["hrl_actual"] = None

    if all_agree and factors["uniquely_admissible_conclusion"] is True:
        factors["insufficient_evidence_to_distinguish_mechanisms"] = True
        not_distinguishable.append(
            "UNIQUE_ADMISSIBLE_CONCLUSION_MAKES_MECHANISM_CONTRIBUTION_INDISTINGUISHABLE_ON_THIS_DECISION")
    if factors["structural_redundancy_of_hrl"] is True:
        factors["insufficient_evidence_to_distinguish_mechanisms"] = True
        not_distinguishable.append(
            "HRL_NOT_CALLED_OR_NOT_USED_ON_THIS_DECISION")
    if factors["insufficient_evidence_to_distinguish_mechanisms"] is None:
        factors["insufficient_evidence_to_distinguish_mechanisms"] = (
            not bool(all_agree) or bool(not_distinguishable))
    if not all_agree:
        notes.append("Central controls did not all agree; see outcome and trace details.")
    if errors:
        notes.append("Some controls failed closed: " + ", ".join(
            f"{k}:{v}" for k, v in errors.items()))
    return {
        "classifier_version": "nexus-173c-agreement-classifier/1",
        "central_controls": central_ids,
        "outcomes": outcomes,
        "all_central_agree": all_agree,
        "factors": factors,
        "details": details,
        "supported_attributions": supported,
        "not_distinguishable_or_unestablished": not_distinguishable,
        "notes": notes,
        "causal_status": "NO_CAUSAL_DECISIVENESS_CLAIMED_WITHOUT_ISOLATED_INTERVENTION",
        "hrl_superiority_claimed": False,
    }


def run_comparison(public_case, repo_root, controls=CONTROL_IDS,
                   checkpoints_dir=None, device="cpu",
                   required_corroboration=2, use_hrl_bootstrap=None,
                   hrl_overlay=None, hrl_seed=174001, nexus173b_root=None):
    root = resolve_173b_root(nexus173b_root, repo_root)
    bmod = load_173b_module(root)
    bmod.assert_public_payload(public_case)
    support = _load_b_controls(root)
    case = copy.deepcopy(public_case)
    requested = [str(c).upper() for c in controls]
    unknown = [c for c in requested if c not in CONTROL_IDS]
    if unknown:
        raise ValueError(f"unknown control ids: {unknown}")

    results = {}
    comparable = {}
    # Run native controls first (including C/D) so E can receive only the
    # public bootstrap-derived prior schema as a separate evaluator reference.
    for control_id in requested:
        if control_id == "E":
            continue
        cfg = support["controls"].get_control(control_id)
        if not cfg.get("native"):
            continue
        try:
            result = _run_instrumented_native_control(
                control_id, case, repo_root, checkpoints_dir=checkpoints_dir,
                device=device, required_corroboration=required_corroboration,
                use_hrl_bootstrap=use_hrl_bootstrap, hrl_overlay=hrl_overlay,
                hrl_seed=hrl_seed, nexus173b_root=root)
        except Exception as exc:
            result = {
                "control_id": control_id,
                "control_config": cfg,
                "native": True,
                "execution_status": "ERROR",
                "error": f"{type(exc).__name__}: {exc}",
                "comparable": comparable_view_from_baseline(control_id, cfg, {}),
            }
        results[control_id] = result
        comparable[control_id] = result.get("comparable") or comparable_view_from_baseline(
            control_id, cfg, result)

    if "E" in requested:
        cfg = support["controls"].get_control("E")
        reference_case = copy.deepcopy(case)
        prior_schema = reference_case.get("prior_schema")
        prior_contexts = reference_case.get("prior_contexts")
        prior_note = {"status": "SUPPLIED_IN_PUBLIC_CASE"}
        if prior_schema is None:
            derived_schema, derived_contexts, prior_note = _derive_prior_for_reference(
                results)
            if derived_schema is not None:
                reference_case["prior_schema"] = derived_schema
                reference_case.setdefault(
                    "prior_contexts", derived_contexts or ["default"])
        try:
            reference = support["controls"].make_classical_reference(
                required_corroboration=required_corroboration)
            ref_result = reference.evaluate(reference_case)
            view = comparable_view_from_classical(ref_result, cfg)
            results["E"] = {
                "control_id": "E",
                "control_config": cfg,
                "native": False,
                "separate_from_native_learner": True,
                "execution_status": "COMPLETED",
                "reference_result": ref_result,
                "prior_schema_source": prior_note,
                "comparable": view,
            }
            comparable["E"] = view
        except Exception as exc:
            results["E"] = {
                "control_id": "E",
                "control_config": cfg,
                "native": False,
                "separate_from_native_learner": True,
                "execution_status": "ERROR",
                "error": f"{type(exc).__name__}: {exc}",
            }

    classification = classify_agreement(comparable, native_results=results)
    return {
        "comparison_version": "NEXUS-173-C",
        "public_case_sha256": bmod.sha256_obj(case),
        "requested_controls": requested,
        "controls": results,
        "comparable_decisions": comparable,
        "agreement_classification": classification,
        "notes": [
            "Controls C, D and E are not assumed to use different mechanisms merely because labels differ.",
            "E is a separate evaluator-side classical truth-maintenance reference and is never supplied to the native learner.",
            "No HRL superiority or causal decisiveness is claimed without isolated intervention evidence.",
        ],
    }


def _write_json_exclusive(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True,
                  allow_nan=False, sort_keys=True)
        stream.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="public case JSON (no gold/evaluator fields)")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--controls", default="A,B,C,D,E,F")
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--bootstrap-use-hrl", action="store_true")
    parser.add_argument("--hrl-overlay", type=Path, default=None)
    parser.add_argument("--hrl-seed", type=int, default=174001)
    parser.add_argument("--nexus173b-root", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    public_case = json.loads(args.input.read_text(encoding="utf-8"))
    controls = tuple(x.strip() for x in args.controls.split(",") if x.strip())
    result = run_comparison(
        public_case, args.repo_root, controls=controls,
        checkpoints_dir=args.checkpoints, device=args.device,
        required_corroboration=args.required_corroboration,
        use_hrl_bootstrap=(True if args.bootstrap_use_hrl else None),
        hrl_overlay=args.hrl_overlay, hrl_seed=args.hrl_seed,
        nexus173b_root=args.nexus173b_root)
    _write_json_exclusive(args.output, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
