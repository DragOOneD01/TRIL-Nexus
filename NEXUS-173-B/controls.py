#!/usr/bin/env python3
"""NEXUS-173-B control configurations A-F and matched-evidence runner.

All native configurations receive the same public evidence/observations through
this runner. Configuration E is an evaluator-side classical reference and is
never imported into or passed into the native learner runtime.
"""

from __future__ import annotations

import copy

from classical_reference import ClassicalTruthMaintenanceReference
from reconsideration_runtime import (
    EvidenceIntegrityError,
    ReconsiderationRuntime,
    assert_public_payload,
)

CONTROL_CONFIGS = {
    "A": {
        "name": "frozen_native_baseline",
        "native": True,
        "runtime_mode": "A",
        "hrl_enabled": False,
        "description": "Frozen native baseline behavior: R12 observe_acquire only; conflict/commitment behavior unchanged; no new reconsideration policy.",
    },
    "B": {
        "name": "no_reconsideration_baseline",
        "native": True,
        "runtime_mode": "B",
        "hrl_enabled": False,
        "description": "Matched-evidence no-reconsideration baseline: conflicts recorded; old commitment persists; no alternative/evidence reconsideration update.",
    },
    "C": {
        "name": "native_reconsideration_with_hrl",
        "native": True,
        "runtime_mode": "C",
        "hrl_enabled": True,
        "description": "Native reconsideration with frozen HRL/Frontier initialization, evidence-constrained alternative selection when multiple candidates tie, and HRL operation-planning hooks.",
    },
    "D": {
        "name": "native_reconsideration_without_hrl",
        "native": True,
        "runtime_mode": "D",
        "hrl_enabled": False,
        "description": "Matched native reconsideration without HRL/Frontier selection: unique evidence-selected candidates may proceed; multiple tied admissible candidates abstain rather than using a hidden Python selection.",
    },
    "E": {
        "name": "classical_truth_maintenance_reference",
        "native": False,
        "runtime_mode": None,
        "hrl_enabled": False,
        "description": "Evaluator-side classical belief-revision/truth-maintenance reference; separate process/module; never learner-visible or imported by native runtime.",
    },
    "F": {
        "name": "no_conflict_trigger_control",
        "native": True,
        "runtime_mode": "F",
        "hrl_enabled": False,
        "description": "Policy runtime with conflict detection/record but no conflict-to-reconsideration trigger; old commitment remains; tests whether reconsideration trigger itself matters.",
    },
}


def list_controls():
    return copy.deepcopy(CONTROL_CONFIGS)


def get_control(control_id):
    key = str(control_id).upper()
    if key not in CONTROL_CONFIGS:
        raise ValueError(f"unknown control configuration: {control_id}")
    return copy.deepcopy(CONTROL_CONFIGS[key])


def make_native_runtime(control_id, repo_root, state_path=None,
                        checkpoints_dir=None, device="cpu", hrl_seed=174001,
                        required_corroboration=2, hrl_overlay=None):
    cfg = get_control(control_id)
    if not cfg["native"]:
        raise ValueError(
            f"configuration {control_id} ({cfg['name']}) is evaluator-side non-native; "
            "use make_classical_reference")
    return ReconsiderationRuntime(
        repo_root, state_path=state_path, mode=cfg["runtime_mode"],
        checkpoints_dir=checkpoints_dir, device=device, hrl_seed=hrl_seed,
        required_corroboration=required_corroboration,
        hrl_overlay=hrl_overlay)


def make_classical_reference(required_corroboration=2):
    return ClassicalTruthMaintenanceReference(
        required_corroboration=required_corroboration)


def _normalize_public_case(public_case):
    assert_public_payload(public_case)
    if not isinstance(public_case, dict):
        raise EvidenceIntegrityError("public case must be an object")
    return copy.deepcopy(public_case)


def run_control(control_id, public_case, repo_root, state_path=None,
                checkpoints_dir=None, device="cpu", required_corroboration=2,
                use_hrl_bootstrap=None, hrl_overlay=None):
    """Run one configuration over matched public evidence (no gold accepted).

    public_case fields (public only):
      bootstrap_experiences: list of public before/after experiences
      observations: list of public observations (tokens/before/after/context)
      queries: optional list of token sequences to query after processing
    """
    cfg = get_control(control_id)
    case = _normalize_public_case(public_case)
    observations = case.get("observations") or []
    bootstrap = case.get("bootstrap_experiences") or []
    queries = case.get("queries") or []
    if not cfg["native"]:
        return {
            "control": copy.deepcopy(cfg),
            "native": False,
            "separate_from_native_learner": True,
            "reference_result": make_classical_reference(
                required_corroboration=required_corroboration).evaluate(case),
            "observations_processed": 0,
            "note": "classical reference is evaluator-side only",
        }
    runtime = make_native_runtime(
        control_id, repo_root, state_path=state_path,
        checkpoints_dir=checkpoints_dir, device=device,
        required_corroboration=required_corroboration,
        hrl_overlay=hrl_overlay)
    bootstrap_result = None
    if bootstrap:
        use_hrl = use_hrl_bootstrap
        if use_hrl is None:
            use_hrl = (control_id.upper() == "C")
        bootstrap_result = runtime.bootstrap_from_experiences(
            bootstrap, context=case.get("context", "default"), use_hrl=use_hrl)
    responses = []
    for obs in observations:
        responses.append(runtime.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation")))
    query_results = [runtime.query(tokens, context=case.get("context", "default"))
                     for tokens in queries]
    last_decision = None
    for response in reversed(responses):
        if response.get("decision"):
            last_decision = response["decision"]
            break
    return {
        "control": copy.deepcopy(cfg),
        "native": True,
        "bootstrap": bootstrap_result,
        "responses": responses,
        "queries": query_results,
        "last_decision": last_decision,
        "status": runtime.status_summary(),
    }
