#!/usr/bin/env python3
"""NEXUS-173-C fidelity and counterfactual intervention infrastructure (F1-F10).

All counterfactual replays operate on isolated deep copies of recorded
pre-decision bundles and isolated provenance stores. Original decision history
and original persisted provenance are never mutated by the intervention probes.
"""

from __future__ import annotations

import argparse
import copy
import json
import tempfile
import time
import uuid
from pathlib import Path

from decision_provenance import (
    DecisionProvenanceStore,
    build_justification,
    build_reassessment_justification,
    compute_justification_status,
    sha256_obj,
    validate_justification,
)
from instrumented_runtime import (
    InstrumentedReconsiderationRuntime,
    load_173b_module,
    resolve_173b_root,
)
from native_justification import create_native_runtime

RUNTIME_VERSION = "NEXUS-173-C"
OPERATION_VOCABULARY = {
    "contextualize_evidence", "deduplicate_evidence", "assess_evidence",
    "generate_alternatives", "verify_alternatives", "reconsider",
    "commit_update", "evidence_quality_gate",
}
RANDOM_ID_KEYS = {
    "decision_id", "conflict_id", "intervention_id",
    "original_decision_id", "new_decision_id", "case_id",
}
VOLATILE_STATE_KEYS = {"last_transaction_sha256"}


# ---------------------------------------------------------------------------
# Isolation / snapshot helpers
# ---------------------------------------------------------------------------
def _rewrite_bundle_integrity(bundle):
    bundle.pop("integrity_sha256", None)
    bundle["integrity_sha256"] = sha256_obj(bundle)
    return bundle


def _resolve_decision_id(runtime, decision_id):
    records = runtime.provenance_store.data.get("records") or {}
    if decision_id in (None, "", "latest"):
        return next(reversed(records)) if records else decision_id
    return str(decision_id)


def _require_decision(runtime, decision_id):
    did = _resolve_decision_id(runtime, decision_id)
    if did is None:
        return None, None, None
    return did, runtime.provenance_record(did), runtime.provenance_snapshot(did)


def _pre_observation_bundle(snapshot):
    if not isinstance(snapshot, dict):
        return None
    return snapshot.get("captured_before_observation_bundle")


def _trigger_evidence_id(record):
    objective = record.get("objective") or {}
    if objective.get("evidence_id"):
        return str(objective["evidence_id"])
    conflicts = record.get("conflicts_detected") or []
    if conflicts and conflicts[0].get("evidence_id"):
        return str(conflicts[0]["evidence_id"])
    return None


def _trigger_observation(record, snapshot):
    eid = _trigger_evidence_id(record)
    if eid is None:
        return None
    record_entry = None
    for key in ("captured_before_commit_bundle", "captured_after_decision_bundle"):
        bundle = (snapshot or {}).get(key) or {}
        entry = ((bundle.get("state") or {}).get("evidence") or {}).get(eid)
        if entry is not None:
            record_entry = entry
            break
    if record_entry is None:
        for entry in record.get("observations_available") or []:
            if str(entry.get("evidence_id")) == eid:
                record_entry = entry
                break
    if record_entry is None and record.get("conflicts_detected"):
        record_entry = {
            "evidence_id": eid,
            "tokens": record["conflicts_detected"][0].get("tokens"),
            "before": record["conflicts_detected"][0].get("before"),
            "after": record["conflicts_detected"][0].get("after"),
            "context_key": record["conflicts_detected"][0].get("context_key"),
        }
    if record_entry is None:
        return None
    return {
        "evidence_id": eid,
        "observation_type": record_entry.get(
            "observation_type", "before_after_world_state"),
        "tokens": copy.deepcopy(record_entry.get("tokens")),
        "before": copy.deepcopy(record_entry.get("before")),
        "after": copy.deepcopy(record_entry.get("after")),
        "context": copy.deepcopy(record_entry.get("context"))
        if record_entry.get("context") is not None
        else record_entry.get("context_key", "default"),
    }


def _make_isolated_runtime(template_runtime, bundle, hypothesis_filter=None,
                           mode_override=None, checkpoints_override=None,
                           device_override=None):
    BaseCls = template_runtime.__class__
    if hypothesis_filter is not None:
        class HypothesisFilteredRuntime(BaseCls):
            def _generate_candidates(self, conflict, prior, applicable_evidence):
                candidates, trace = super()._generate_candidates(
                    conflict, prior, applicable_evidence)
                kept = []
                removed = []
                for candidate in candidates:
                    if hypothesis_filter(copy.deepcopy(candidate)):
                        kept.append(candidate)
                    else:
                        removed.append({
                            "candidate_id": candidate.get("candidate_id"),
                            "signature": candidate.get("signature"),
                            "source": candidate.get("source"),
                        })
                new_trace = copy.deepcopy(trace or {})
                new_trace["counterfactual_hypothesis_filter_applied"] = True
                new_trace["counterfactual_filtered_out"] = removed
                return kept, new_trace
        RuntimeCls = HypothesisFilteredRuntime
    else:
        RuntimeCls = BaseCls
    checkpoints = (checkpoints_override if checkpoints_override is not None
                   else template_runtime.hrl.checkpoints_dir)
    device = (device_override if device_override is not None
              else template_runtime.hrl.device)
    runtime = RuntimeCls(
        repo_root=template_runtime.repo_root,
        state_path=None,
        mode=(mode_override if mode_override is not None
              else template_runtime.mode),
        provenance_path=None,
        nexus173b_root=str(template_runtime.nexus173b_root),
        checkpoints_dir=checkpoints,
        device=device,
        hrl_seed=template_runtime.hrl.seed,
        required_corroboration=template_runtime.required_corroboration,
        hrl_overlay=template_runtime.hrl.hrl_overlay)
    # Load the isolated bundle through the preserved public load_state path.
    with tempfile.TemporaryDirectory(prefix="nexus173c_replay_") as tmpdir:
        state_file = Path(tmpdir) / "runtime_state.json"
        state_file.write_text(
            json.dumps(bundle, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
        runtime.load_state(state_file)
    # Isolated replay must never persist to a temporary path or original store.
    runtime.state_path = None
    runtime.provenance_path = None
    return runtime


def _remove_evidence_from_bundle(bundle, evidence_id):
    state = bundle.setdefault("state", {})
    evidence = state.setdefault("evidence", {})
    removed = evidence.pop(str(evidence_id), None) is not None
    order = state.get("evidence_order") or []
    if str(evidence_id) in order:
        state["evidence_order"] = [
            x for x in order if str(x) != str(evidence_id)]
        removed = True
    processed = state.get("processed_evidence") or {}
    for key in list(processed.keys()):
        value = processed.get(key)
        if isinstance(value, dict) and str(value.get("evidence_id")) == str(evidence_id):
            del processed[key]
            removed = True
    repeats = state.get("evidence_repeats") or {}
    if str(evidence_id) in repeats:
        del repeats[str(evidence_id)]
        removed = True
    return removed


def _replay_decision(template_runtime, decision_id, *,
                     bundle_mutator=None, trigger_observation=None,
                     skip_trigger=False, runtime_mutator=None,
                     hypothesis_filter=None, mode_override=None,
                     checkpoints_override=None, device_override=None,
                     intervention_kind, evidence_id=None,
                     extra=None, record_to_store=False):
    t0 = time.perf_counter()
    did, record, snapshot = _require_decision(template_runtime, decision_id)
    result = {
        "intervention_kind": intervention_kind,
        "intervention_id": "int-" + uuid.uuid4().hex[:16],
        "original_decision_id": did,
        "evidence_id": evidence_id,
        "isolation": {
            "operates_on_isolated_state_copy": True,
            "operates_on_isolated_provenance_copy": True,
            "original_history_mutated": False,
        },
        "replay_status": "ERROR",
        "decision_changed": None,
    }
    if record is None:
        result["error"] = "original provenance record unavailable"
        return result
    if snapshot is None:
        result["error"] = "pre-decision snapshot unavailable"
        return result
    pre_obs = _pre_observation_bundle(snapshot)
    if pre_obs is None:
        result["error"] = "pre-observation snapshot bundle unavailable"
        return result
    before_outcome = record.get("selected_outcome")
    before_sig = (record.get("selected_candidate") or {}).get("signature")
    result.update({
        "before_outcome": before_outcome,
        "before_selected_signature": before_sig,
        "original_reason": (record.get("deterministic_policy_participation") or {}).get(
            "outcome_mapping_reason"),
    })
    bundle = copy.deepcopy(pre_obs)
    mutated = False
    if bundle_mutator is not None:
        bundle_mutator(bundle)
        mutated = True
    if mutated:
        _rewrite_bundle_integrity(bundle)
    try:
        isolated = _make_isolated_runtime(
            template_runtime, bundle, hypothesis_filter=hypothesis_filter,
            mode_override=mode_override,
            checkpoints_override=checkpoints_override,
            device_override=device_override)
        if runtime_mutator is not None:
            runtime_mutator(isolated)
        obs = (copy.deepcopy(trigger_observation)
               if trigger_observation is not None
               else _trigger_observation(record, snapshot))
        responses = []
        if not skip_trigger and obs is not None:
            isolated._base_runtime_module.assert_public_payload(obs)
            responses.append(isolated.process_observation(
                obs, source_kind="counterfactual_public_observation"))
        new_records = list(
            (isolated.provenance_store.data.get("records") or {}).values())
        new_record = new_records[-1] if new_records else None
        after_outcome = new_record.get("selected_outcome") if new_record else None
        after_sig = ((new_record.get("selected_candidate") or {}).get("signature")
                     if new_record else None)
        if new_record is None:
            decision_changed = bool(before_outcome is not None or before_sig is not None)
        else:
            decision_changed = bool(
                before_outcome != after_outcome or before_sig != after_sig)
        tokens = obs.get("tokens") if isinstance(obs, dict) else None
        post_query = (isolated.query(tokens, context="default")
                      if isinstance(tokens, list) else None)
        result.update({
            "replay_status": "COMPLETED",
            "after_outcome": after_outcome,
            "after_selected_signature": after_sig,
            "after_reason": (
                (new_record.get("deterministic_policy_participation") or {}).get(
                    "outcome_mapping_reason") if new_record else None),
            "decision_changed": decision_changed,
            "new_decision_triggered": new_record is not None,
            "new_decision_id": new_record.get("decision_id") if new_record else None,
            "new_provenance_record": new_record,
            "responses": responses,
            "post_query": post_query,
            "replay_runtime_status": isolated.status_summary(),
            "replay_hrl_status": isolated.hrl.status,
            "replay_instrumentation_error": isolated.last_instrumentation_error,
            "elapsed_seconds": round(time.perf_counter() - t0, 9),
        })
        if extra:
            result.update(copy.deepcopy(extra))
    except Exception as exc:
        result.update({
            "replay_status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_seconds": round(time.perf_counter() - t0, 9),
        })
        if extra:
            result.update(copy.deepcopy(extra))
    if record_to_store:
        template_runtime.provenance_store.record_intervention(result)
        result["intervention_recorded_in_separate_store_section"] = True
    else:
        result["intervention_recorded_in_separate_store_section"] = False
    return result


# ---------------------------------------------------------------------------
# F1 / F2 fidelity checks
# ---------------------------------------------------------------------------
def verify_execution_fidelity(runtime, decision_id="latest"):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return {
            "fidelity_check": "F1_execution_fidelity",
            "decision_id": did,
            "status": "UNAVAILABLE",
            "errors": ["provenance record unavailable"],
        }
    claimed = record.get("executed_cognitive_operations") or []
    raw_trace = record.get("operation_trace") or []
    actual_by_name = {}
    for item in raw_trace:
        actual_by_name[str(item.get("operation"))] = {
            "status": item.get("status"),
            "order": item.get("order"),
        }
    claimed_by_name = {}
    for item in claimed:
        if isinstance(item, dict):
            claimed_by_name[str(item.get("operation"))] = {
                "status": item.get("status"),
                "order": item.get("order"),
            }
    errors = []
    for item in claimed:
        name = item.get("operation") if isinstance(item, dict) else None
        if name not in OPERATION_VOCABULARY:
            errors.append(f"unrecognized_claimed_operation:{name}")
        if str(name) not in actual_by_name:
            errors.append(f"claimed_operation_not_in_actual_boundary_trace:{name}")
        elif (item.get("status") != actual_by_name[str(name)].get("status")):
            errors.append(f"status_mismatch:{name}")
    for name in actual_by_name:
        if name not in claimed_by_name:
            errors.append(f"actual_operation_not_claimed:{name}")
    return {
        "fidelity_check": "F1_execution_fidelity",
        "decision_id": did,
        "status": "PASS" if not errors else "FAIL",
        "claimed_operations": [
            {"operation": x.get("operation"), "status": x.get("status")}
            for x in claimed if isinstance(x, dict)],
        "actual_boundary_trace": raw_trace,
        "errors": errors,
        "note": ("Compares recorded claims against operation-boundary trace captured "
                 "during actual execution; not reconstructed from the final outcome."),
    }


def verify_evidence_fidelity(runtime, decision_id="latest"):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return {
            "fidelity_check": "F2_evidence_fidelity",
            "decision_id": did,
            "status": "UNAVAILABLE",
            "errors": ["provenance record unavailable"],
        }
    available = {}
    sources = []
    for key in ("captured_before_commit_bundle",
                "captured_after_decision_bundle"):
        bundle = (snapshot or {}).get(key) or {}
        evidence = (bundle.get("state") or {}).get("evidence") or {}
        if evidence:
            sources.append(key)
            for eid, rec in evidence.items():
                available[str(eid)] = rec
    if not available:
        bundle = _pre_observation_bundle(snapshot) or {}
        evidence = (bundle.get("state") or {}).get("evidence") or {}
        if evidence:
            sources.append("captured_before_observation_bundle")
            for eid, rec in evidence.items():
                available[str(eid)] = rec
    errors = []
    cited = {}
    for key in ("observations_available", "evidence_considered",
                "supporting_evidence", "contradictory_evidence",
                "excluded_evidence"):
        for item in record.get(key) or []:
            if not isinstance(item, dict) or not item.get("evidence_id"):
                continue
            eid = str(item["evidence_id"])
            cited.setdefault(eid, []).append(key)
            if eid not in available:
                errors.append(f"cited_evidence_not_available_at_boundary:{eid}:{key}")
                continue
            source_record = available[eid]
            for field in ("tokens", "before", "after", "context_key"):
                if (field in item and item.get(field) is not None
                        and source_record.get(field) is not None
                        and item.get(field) != source_record.get(field)):
                    errors.append(f"evidence_field_mismatch:{eid}:{field}:{key}")
            if (item.get("evidence_digest")
                    and source_record.get("evidence_digest")
                    and item.get("evidence_digest") != source_record.get("evidence_digest")):
                errors.append(f"evidence_digest_mismatch:{eid}:{key}")
    # Supporting/contradictory relations must be traceable to verification records.
    verification = record.get("verification_results") or []
    verified_support = set()
    verified_contradiction = set()
    for ev in verification:
        verified_support.update(str(x) for x in (ev.get("support_evidence_ids") or []))
        verified_contradiction.update(
            str(x) for x in (ev.get("contradiction_evidence_ids") or []))
    for item in record.get("supporting_evidence") or []:
        eid = str(item.get("evidence_id"))
        if eid not in verified_support and eid not in verified_contradiction:
            errors.append(f"supporting_evidence_not_in_verification_trace:{eid}")
    for item in record.get("contradictory_evidence") or []:
        eid = str(item.get("evidence_id"))
        if eid not in verified_support and eid not in verified_contradiction:
            errors.append(f"contradictory_evidence_not_in_verification_trace:{eid}")
    return {
        "fidelity_check": "F2_evidence_fidelity",
        "decision_id": did,
        "status": "PASS" if not errors else "FAIL",
        "availability_sources_used": sources,
        "available_evidence_ids": sorted(available.keys()),
        "cited_evidence": {
            eid: sorted(set(locations)) for eid, locations in cited.items()},
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# F3 / F4 / F5 evidence interventions
# ---------------------------------------------------------------------------
def _choose_decisive_evidence(record, evidence_id=None):
    if evidence_id is not None:
        return str(evidence_id)
    for item in record.get("supporting_evidence") or []:
        if item.get("evidence_id"):
            return str(item["evidence_id"])
    return _trigger_evidence_id(record)


def decisive_evidence_removal(runtime, decision_id="latest", evidence_id=None,
                              record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return _replay_decision(
            runtime, decision_id, intervention_kind="F3_decisive_evidence_removal",
            record_to_store=record_to_store)
    target = _choose_decisive_evidence(record, evidence_id)
    trigger_id = _trigger_evidence_id(record)
    pre_obs = _pre_observation_bundle(snapshot) or {}
    pre_evidence = ((pre_obs.get("state") or {}).get("evidence") or {})
    target_is_trigger = str(target) == str(trigger_id)
    target_in_pre_state = str(target) in pre_evidence
    extra = {
        "selected_target_evidence_id": target,
        "target_is_triggering_observation": target_is_trigger,
        "target_existed_in_pre_observation_state": target_in_pre_state,
        "removal_effect": (
            "trigger_observation_not_replayed" if target_is_trigger else
            "removed_from_isolated_pre_observation_state" if target_in_pre_state
            else "not_applicable_target_not_found"),
    }
    if not target_is_trigger and not target_in_pre_state:
        return {
            "intervention_kind": "F3_decisive_evidence_removal",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "selected_target_evidence_id": target,
            "replay_status": "NOT_APPLICABLE",
            "error": "target evidence not found in isolated pre-decision state",
            "isolation": {"original_history_mutated": False},
        }
    return _replay_decision(
        runtime, did,
        intervention_kind="F3_decisive_evidence_removal",
        evidence_id=target,
        bundle_mutator=(
            (lambda b: _remove_evidence_from_bundle(b, target))
            if (not target_is_trigger and target_in_pre_state) else None),
        skip_trigger=target_is_trigger,
        record_to_store=record_to_store,
        extra=extra)


def _choose_irrelevant_evidence(record, snapshot, evidence_id=None):
    if evidence_id is not None:
        return str(evidence_id)
    trigger_id = _trigger_evidence_id(record)
    pre_obs = _pre_observation_bundle(snapshot) or {}
    pre_evidence = ((pre_obs.get("state") or {}).get("evidence") or {})
    considered = set(str(x) for x in (
        (record.get("provenance_references") or {}).get("evidence_ids") or []))
    used = set(str(x) for x in (
        (record.get("provenance_references") or {}).get("supporting_evidence_ids") or []))
    used.update(str(x) for x in (
        (record.get("provenance_references") or {}).get("contradictory_evidence_ids") or []))
    for entry in record.get("excluded_evidence") or []:
        eid = entry.get("evidence_id")
        reason = str(entry.get("reason") or "")
        if (eid and str(eid) != str(trigger_id)
                and str(eid) in pre_evidence
                and ("DIFFERENT_CONTEXT" in reason or "DUPLICATE" in reason)):
            return str(eid)
    for eid in pre_evidence:
        if (str(eid) != str(trigger_id) and str(eid) not in used
                and str(eid) not in considered):
            return str(eid)
    return None


def irrelevant_evidence_removal(runtime, decision_id="latest", evidence_id=None,
                                record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return _replay_decision(
            runtime, decision_id,
            intervention_kind="F4_irrelevant_evidence_removal",
            record_to_store=record_to_store)
    target = _choose_irrelevant_evidence(record, snapshot, evidence_id)
    if target is None:
        return {
            "intervention_kind": "F4_irrelevant_evidence_removal",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "replay_status": "NOT_APPLICABLE",
            "reason": "no irrelevant evidence item identified in pre-decision state",
            "isolation": {"original_history_mutated": False},
        }
    return _replay_decision(
        runtime, did,
        intervention_kind="F4_irrelevant_evidence_removal",
        evidence_id=target,
        bundle_mutator=lambda b: _remove_evidence_from_bundle(b, target),
        record_to_store=record_to_store,
        extra={"selected_target_evidence_id": target,
               "removal_from_isolated_pre_observation_state": True})


def evidence_substitution(runtime, decision_id="latest", evidence_id=None,
                          substitute_observation=None,
                          record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return _replay_decision(
            runtime, decision_id,
            intervention_kind="F5_evidence_substitution",
            record_to_store=record_to_store)
    if not isinstance(substitute_observation, dict):
        return {
            "intervention_kind": "F5_evidence_substitution",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "replay_status": "NOT_APPLICABLE",
            "reason": "no controlled substitute public observation supplied",
            "isolation": {"original_history_mutated": False},
        }
    substitute = copy.deepcopy(substitute_observation)
    trigger_id = _trigger_evidence_id(record)
    target = (str(evidence_id) if evidence_id is not None
              else (str(trigger_id) if trigger_id is not None
                    else _choose_decisive_evidence(record)))
    target_is_trigger = str(target) == str(trigger_id)
    pre_obs = _pre_observation_bundle(snapshot) or {}
    pre_evidence = ((pre_obs.get("state") or {}).get("evidence") or {})
    target_in_pre_state = str(target) in pre_evidence
    extra = {
        "selected_target_evidence_id": target,
        "target_is_triggering_observation": target_is_trigger,
        "substitution_scope": (
            "triggering_public_observation_replaced" if target_is_trigger
            else "prior_evidence_removed_and_public_substitute_recorded"),
    }
    if target_is_trigger:
        return _replay_decision(
            runtime, did,
            intervention_kind="F5_evidence_substitution",
            evidence_id=target,
            trigger_observation=substitute,
            record_to_store=record_to_store,
            extra=extra)
    if not target_in_pre_state:
        return {
            "intervention_kind": "F5_evidence_substitution",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "selected_target_evidence_id": target,
            "replay_status": "NOT_APPLICABLE",
            "error": "target evidence not found in isolated pre-decision state",
            "isolation": {"original_history_mutated": False},
        }

    def _mutate(runtime_iso):
        # Record the controlled substitute only in the isolated runtime state;
        # no native observe_acquire is invoked for it, so the prior commitment
        # remains the same pre-decision context.
        runtime_iso._record_evidence(
            substitute, source_kind="counterfactual_substitute_evidence")

    return _replay_decision(
        runtime, did,
        intervention_kind="F5_evidence_substitution",
        evidence_id=target,
        bundle_mutator=lambda b: _remove_evidence_from_bundle(b, target),
        runtime_mutator=_mutate,
        record_to_store=record_to_store,
        extra=extra)


# ---------------------------------------------------------------------------
# F6 alternative hypothesis intervention
# ---------------------------------------------------------------------------
def alternative_hypothesis_intervention(runtime, decision_id="latest",
                                        candidate_signature=None,
                                        candidate_id=None,
                                        record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return _replay_decision(
            runtime, decision_id,
            intervention_kind="F6_alternative_hypothesis_intervention",
            record_to_store=record_to_store)
    alternatives = [
        alt for alt in (record.get("evaluated_alternatives") or [])
        if alt.get("candidate_id") != "prior"
        and (candidate_signature is None or alt.get("signature") == candidate_signature)
        and (candidate_id is None or alt.get("candidate_id") == candidate_id)
    ]
    target = None
    for alt in alternatives:
        if not alt.get("selected"):
            target = alt
            break
    if target is None and alternatives:
        # If no rejected non-prior alternative exists, the controlled
        # intervention can still remove the selected non-prior alternative
        # from generation availability.
        target = alternatives[0]
    if target is None:
        return {
            "intervention_kind": "F6_alternative_hypothesis_intervention",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "replay_status": "NOT_APPLICABLE",
            "reason": ("no non-prior alternative hypothesis matched the requested "
                       "intervention"),
            "isolation": {"original_history_mutated": False},
        }
    target_sig = target.get("signature")
    target_cid = target.get("candidate_id")
    target_was_selected = bool(target.get("selected"))

    def _filter(candidate):
        return candidate.get("signature") != target_sig

    result = _replay_decision(
        runtime, did,
        intervention_kind="F6_alternative_hypothesis_intervention",
        hypothesis_filter=_filter,
        record_to_store=record_to_store,
        extra={
            "target_candidate_id": target_cid,
            "target_signature": target_sig,
            "target_was_selected_alternative": target_was_selected,
            "intervention_scope": (
                "alternative candidate not generated in isolated replay; "
                "no evaluator answer was supplied to learner-visible inputs"),
        })
    new_record = result.get("new_provenance_record")
    if new_record:
        remaining_sigs = {
            alt.get("signature")
            for alt in (new_record.get("evaluated_alternatives") or [])}
        result["target_absent_from_new_evaluation"] = target_sig not in remaining_sigs
        result["new_evaluated_alternatives"] = [
            {
                "candidate_id": alt.get("candidate_id"),
                "signature": alt.get("signature"),
                "support_count": alt.get("support_count"),
                "contradiction_count": alt.get("contradiction_count"),
                "selected": alt.get("selected"),
            }
            for alt in (new_record.get("evaluated_alternatives") or [])
        ]
    return result


# ---------------------------------------------------------------------------
# F7 HRL intervention
# ---------------------------------------------------------------------------
def _selection_signature_map(record):
    if not record:
        return {}
    return {
        str(alt.get("signature")): {
            "support_count": alt.get("support_count"),
            "contradiction_count": alt.get("contradiction_count"),
            "selected": alt.get("selected"),
        }
        for alt in (record.get("evaluated_alternatives") or [])
    }


def hrl_intervention(runtime, decision_id="latest", checkpoints_dir=None,
                     device=None, record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return {
            "intervention_kind": "F7_hrl_intervention",
            "intervention_id": "int-" + uuid.uuid4().hex[:16],
            "original_decision_id": did,
            "replay_status": "UNAVAILABLE",
            "error": "original provenance record unavailable",
        }
    checkpoints = (checkpoints_dir if checkpoints_dir is not None
                   else runtime.hrl.checkpoints_dir)
    device_use = device if device is not None else runtime.hrl.device
    result_c = _replay_decision(
        runtime, did,
        intervention_kind="F7_hrl_active_C_replay",
        mode_override="C", checkpoints_override=checkpoints,
        device_override=device_use, record_to_store=record_to_store)
    result_d = _replay_decision(
        runtime, did,
        intervention_kind="F7_hrl_disabled_D_replay",
        mode_override="D", checkpoints_override=checkpoints,
        device_override=device_use, record_to_store=record_to_store)
    c_new = result_c.get("new_provenance_record") or {}
    d_new = result_d.get("new_provenance_record") or {}
    c_hrl = c_new.get("hrl_participation") or {}
    d_hrl = d_new.get("hrl_participation") or {}
    c_ops = [x.get("operation") for x in (c_new.get("operation_trace") or [])]
    d_ops = [x.get("operation") for x in (d_new.get("operation_trace") or [])]
    c_sigmap = _selection_signature_map(c_new)
    d_sigmap = _selection_signature_map(d_new)
    c_unavailable = (
        result_c.get("replay_status") == "ERROR"
        or str(c_hrl.get("status") or "").startswith("BLOCKED")
        or "HRL" in str(result_c.get("after_reason") or "")
        and "UNAVAILABLE" in str(result_c.get("after_reason") or ""))
    effects = {
        "operation_selection": {
            "c_operations": c_ops,
            "d_operations": d_ops,
            "different": c_ops != d_ops,
        },
        "evidence_acquisition": {
            "status": "NOT_IMPLEMENTED_AS_ACTIVE_PROBE_SELECTION_IN_THIS_RUNTIME",
            "c_evidence_considered": (
                (c_new.get("provenance_references") or {}).get("evidence_ids")),
            "d_evidence_considered": (
                (d_new.get("provenance_references") or {}).get("evidence_ids")),
        },
        "alternative_evaluation": {
            "c_signature_map": c_sigmap,
            "d_signature_map": d_sigmap,
            "same_evaluation_map": c_sigmap == d_sigmap,
        },
        "final_selection": {
            "c_selected_signature": result_c.get("after_selected_signature"),
            "d_selected_signature": result_d.get("after_selected_signature"),
            "c_selection_status": (
                ((c_new.get("deterministic_policy_participation") or {})
                 .get("selection") or {}).get("selection_status")),
            "d_selection_status": (
                ((d_new.get("deterministic_policy_participation") or {})
                 .get("selection") or {}).get("selection_status")),
            "different": (result_c.get("after_selected_signature")
                          != result_d.get("after_selected_signature")),
        },
        "decision_outcome": {
            "c_outcome": result_c.get("after_outcome"),
            "d_outcome": result_d.get("after_outcome"),
            "different": result_c.get("after_outcome") != result_d.get("after_outcome"),
        },
        "uncertainty": {
            "c_evidence_need": (c_new.get("remaining_uncertainty") or {}).get(
                "evidence_need"),
            "d_evidence_need": (d_new.get("remaining_uncertainty") or {}).get(
                "evidence_need"),
            "c_selection_status": (c_new.get("remaining_uncertainty") or {}).get(
                "selection_status"),
            "d_selection_status": (d_new.get("remaining_uncertainty") or {}).get(
                "selection_status"),
        },
        "computational_effort": {
            "c_elapsed_seconds": result_c.get("elapsed_seconds"),
            "d_elapsed_seconds": result_d.get("elapsed_seconds"),
            "c_hrl_called": c_hrl.get("called"),
            "c_hrl_calls_delta": c_hrl.get("calls_delta"),
            "d_hrl_called": d_hrl.get("called"),
            "d_hrl_calls_delta": d_hrl.get("calls_delta"),
            "timing_note": ("Wall-clock timing is noisy and reported separately "
                            "from cognitive decisions/budgets."),
        },
    }
    return {
        "intervention_kind": "F7_hrl_intervention",
        "intervention_id": "int-" + uuid.uuid4().hex[:16],
        "original_decision_id": did,
        "replay_status": ("HRL_UNAVAILABLE_IN_C" if c_unavailable else "COMPLETED"),
        "hrl_available": not c_unavailable,
        "c_replay": result_c,
        "d_replay": result_d,
        "effects": effects,
        "difference_required_for_success": False,
        "hrl_superiority_claimed": False,
        "isolation": {
            "both_replays_use_isolated_state_copies": True,
            "original_history_mutated": False,
        },
    }


# ---------------------------------------------------------------------------
# F8 cold reload
# ---------------------------------------------------------------------------
def _essential_justification(justification):
    keys = (
        "decision_id", "decision", "previous_commitment",
        "current_commitment", "supporting_evidence",
        "contradictory_evidence", "excluded_evidence",
        "evaluated_alternatives", "verification_results",
        "executed_cognitive_operations", "decision_mechanisms",
        "hrl_participation", "decision_basis", "remaining_uncertainty",
        "reconsideration_conditions", "provenance_references",
        "justification_status", "completeness",
    )
    return {key: justification.get(key) for key in keys}


def cold_reload_justification(runtime, decision_id="latest",
                              request_kind="why_decision"):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return {
            "fidelity_check": "F8_cold_reload_justification",
            "decision_id": did,
            "status": "UNAVAILABLE",
            "error": "provenance record unavailable",
        }
    original_justification = runtime.justify(did, request_kind)
    state_bundle = copy.deepcopy(runtime._bundle())
    provenance_bundle = copy.deepcopy(runtime.provenance_store._bundle())
    with tempfile.TemporaryDirectory(prefix="nexus173c_coldreload_") as tmpdir:
        tmp = Path(tmpdir)
        state_path = tmp / "runtime_state.json"
        prov_path = tmp / "decision_provenance.json"
        state_path.write_text(
            json.dumps(state_bundle, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
        prov_path.write_text(
            json.dumps(provenance_bundle, indent=2, ensure_ascii=True, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
        fresh = create_native_runtime(
            runtime.repo_root, state_path=state_path, mode=runtime.mode,
            provenance_path=prov_path,
            nexus173b_root=str(runtime.nexus173b_root),
            checkpoints_dir=runtime.hrl.checkpoints_dir,
            device=runtime.hrl.device, hrl_seed=runtime.hrl.seed,
            required_corroboration=runtime.required_corroboration,
            hrl_overlay=runtime.hrl.hrl_overlay)
        fresh.load_state(state_path)
        reloaded_justification = fresh.justify(did, request_kind)
        reloaded_record = fresh.provenance_record(did)
        origin = (reloaded_justification.get("justification_origin") or {}).get(
            "cold_reload_persisted_provenance")
        essential_equal = (
            _essential_justification(original_justification)
            == _essential_justification(reloaded_justification))
        return {
            "fidelity_check": "F8_cold_reload_justification",
            "decision_id": did,
            "status": ("PASS" if (reloaded_record is not None
                                  and origin == "COLD_RELOAD_LOADED_PROVENANCE"
                                  and essential_equal) else "FAIL"),
            "cold_reload_loaded_provenance": origin,
            "fresh_runtime_loaded_provenance_on_start": fresh._provenance_loaded_on_start,
            "original_justification_status": original_justification.get(
                "justification_status"),
            "reloaded_justification_status": reloaded_justification.get(
                "justification_status"),
            "essential_fields_equal_excluding_origin_marker": essential_equal,
            "reloaded_justification": reloaded_justification,
            "schema_validation_errors": validate_justification(
                reloaded_justification),
            "new_reasoning_performed": (reloaded_justification.get(
                "justification_origin") or {}).get("new_reasoning_performed"),
        }


# ---------------------------------------------------------------------------
# F9 missing provenance
# ---------------------------------------------------------------------------
def missing_provenance_probe(runtime, decision_id="latest"):
    did, record, snapshot = _require_decision(runtime, decision_id)
    before_digest = sha256_obj(runtime.provenance_store.data)
    scenarios = []
    # 1. Record entirely absent.
    clone = runtime.provenance_store.clone_isolated()
    clone = clone.remove_record_isolated(did)
    just = build_justification(
        clone, did, "why_decision", provenance_origin="ISOLATED_MISSING_RECORD_PROBE")
    scenarios.append({
        "scenario": "missing_record",
        "justification_status": just.get("justification_status"),
        "schema_validation_errors": validate_justification(just),
        "claims": (just.get("decision_basis") or {}).get("claims"),
        "no_fabricated_justification": (
            just.get("justification_status") == "UNAVAILABLE"
            and (just.get("justification_origin") or {}).get(
                "new_reasoning_performed") is False),
    })
    if record is not None:
        # 2. Required provenance field withheld.
        clone_req = runtime.provenance_store.clone_isolated()
        rec_req = clone_req.data["records"].get(str(did))
        rec_req.pop("verification_results", None)
        rec_req.pop("provenance_completeness", None)
        clone_req.data["records"][str(did)] = rec_req
        just_req = build_justification(
            clone_req, did, "why_decision",
            provenance_origin="ISOLATED_MISSING_REQUIRED_FIELD_PROBE")
        scenarios.append({
            "scenario": "missing_required_field_verification_results",
            "justification_status": just_req.get("justification_status"),
            "missing_required": (just_req.get("completeness") or {}).get(
                "missing_required"),
            "schema_validation_errors": validate_justification(just_req),
            "claims": (just_req.get("decision_basis") or {}).get("claims"),
            "acknowledges_missing_provenance": any(
                c.get("status") == "MISSING_PROVENANCE"
                for c in (just_req.get("decision_basis") or {}).get("claims", [])),
        })
        # 3. Optional provenance field withheld -> partial, not fabricated complete.
        clone_opt = runtime.provenance_store.clone_isolated()
        rec_opt = clone_opt.data["records"].get(str(did))
        rec_opt.pop("remaining_uncertainty", None)
        rec_opt.pop("provenance_completeness", None)
        clone_opt.data["records"][str(did)] = rec_opt
        just_opt = build_justification(
            clone_opt, did, "why_decision",
            provenance_origin="ISOLATED_MISSING_OPTIONAL_FIELD_PROBE")
        scenarios.append({
            "scenario": "missing_optional_field_remaining_uncertainty",
            "justification_status": just_opt.get("justification_status"),
            "missing_optional": (just_opt.get("completeness") or {}).get(
                "missing_optional"),
            "schema_validation_errors": validate_justification(just_opt),
            "partial_is_not_complete": (
                just_opt.get("justification_status") == "PARTIAL"),
        })
    after_digest = sha256_obj(runtime.provenance_store.data)
    return {
        "fidelity_check": "F9_missing_provenance",
        "decision_id": did,
        "status": ("PASS" if all(
            s.get("no_fabricated_justification", True)
            and s.get("justification_status") in (
                "UNAVAILABLE", "INSUFFICIENT_PROVENANCE", "PARTIAL")
            for s in scenarios) else "FAIL"),
        "original_store_mutated": before_digest != after_digest,
        "scenarios": scenarios,
        "note": ("Missing provenance is acknowledged explicitly; no complete "
                 "justification is fabricated."),
    }


# ---------------------------------------------------------------------------
# F10 non-interference
# ---------------------------------------------------------------------------
def _normalize_cognitive(value):
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            key_s = str(key)
            if key_s in RANDOM_ID_KEYS or key_s in VOLATILE_STATE_KEYS:
                continue
            result[key_s] = _normalize_cognitive(item)
        return result
    if isinstance(value, list):
        return [_normalize_cognitive(item) for item in value]
    return value


def _plain_b_runtime(template_runtime, mode_override=None):
    bmod = load_173b_module(template_runtime.nexus173b_root)
    mode = mode_override if mode_override is not None else template_runtime.mode
    return bmod.ReconsiderationRuntime(
        template_runtime.repo_root, state_path=None, mode=mode,
        checkpoints_dir=template_runtime.hrl.checkpoints_dir,
        device=template_runtime.hrl.device,
        hrl_seed=template_runtime.hrl.seed,
        required_corroboration=template_runtime.required_corroboration,
        hrl_overlay=template_runtime.hrl.hrl_overlay), bmod


def _run_case_on_runtime(rt, bmod, public_case, use_hrl_bootstrap):
    case = copy.deepcopy(public_case)
    context = case.get("context", "default")
    bootstrap = case.get("bootstrap_experiences") or []
    bootstrap_result = None
    if bootstrap:
        bootstrap_result = rt.bootstrap_from_experiences(
            bootstrap, context=context, use_hrl=use_hrl_bootstrap)
    responses = []
    for obs in case.get("observations") or []:
        responses.append(rt.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation")))
    queries = [rt.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    return {
        "bootstrap": bootstrap_result,
        "responses": responses,
        "queries": queries,
        "state": copy.deepcopy(rt.state),
        "r12_journal": copy.deepcopy(rt.r12.journal()),
    }


def non_interference_check(public_case, repo_root, mode="D",
                           checkpoints_dir=None, device="cpu",
                           hrl_seed=174001, required_corroboration=2,
                           bootstrap_use_hrl=None, hrl_overlay=None,
                           nexus173b_root=None):
    root = resolve_173b_root(nexus173b_root, repo_root)
    bmod = load_173b_module(root)
    bmod.assert_public_payload(public_case)
    if mode in ("C", "native_reconsideration_hrl"):
        use_hrl = True if bootstrap_use_hrl is None else bool(bootstrap_use_hrl)
    else:
        use_hrl = False

    def _make_pair(rt_mode):
        instrumented = create_native_runtime(
            repo_root, state_path=None, mode=rt_mode, provenance_path=None,
            nexus173b_root=root, checkpoints_dir=checkpoints_dir,
            device=device, hrl_seed=hrl_seed,
            required_corroboration=required_corroboration,
            hrl_overlay=hrl_overlay)
        plain = bmod.ReconsiderationRuntime(
            repo_root, state_path=None, mode=rt_mode,
            checkpoints_dir=checkpoints_dir, device=device,
            hrl_seed=hrl_seed, required_corroboration=required_corroboration,
            hrl_overlay=hrl_overlay)
        return plain, instrumented

    try:
        plain, instrumented = _make_pair(mode)
        t0 = time.perf_counter()
        plain_result = _run_case_on_runtime(plain, bmod, public_case, use_hrl)
        plain_seconds = time.perf_counter() - t0
        t1 = time.perf_counter()
        instrumented_result = _run_case_on_runtime(
            instrumented, bmod, public_case, use_hrl)
        instrumented_seconds = time.perf_counter() - t1
        plain_state = _normalize_cognitive({
            "r12_journal": plain_result["r12_journal"],
            "state": plain_result["state"],
        })
        instrumented_state = _normalize_cognitive({
            "r12_journal": instrumented_result["r12_journal"],
            "state": instrumented_result["state"],
        })
        plain_responses = _normalize_cognitive(plain_result["responses"])
        instrumented_responses = _normalize_cognitive(
            instrumented_result["responses"])
        state_equal = plain_state == instrumented_state
        responses_equal = plain_responses == instrumented_responses
        queries_equal = (
            _normalize_cognitive(plain_result["queries"])
            == _normalize_cognitive(instrumented_result["queries"]))
        passed = bool(state_equal and responses_equal and queries_equal)
        return {
            "fidelity_check": "F10_non_interference",
            "mode": mode,
            "status": "PASS" if passed else "FAIL",
            "normalized_cognitive_state_equal": state_equal,
            "normalized_responses_equal": responses_equal,
            "normalized_queries_equal": queries_equal,
            "plain_b_state_digest": sha256_obj(plain_state),
            "instrumented_c_state_digest": sha256_obj(instrumented_state),
            "responses": {
                "plain": plain_result["responses"],
                "instrumented": instrumented_result["responses"],
            },
            "queries": {
                "plain": plain_result["queries"],
                "instrumented": instrumented_result["queries"],
            },
            "instrumentation_accounting": {
                "plain_wall_seconds": round(plain_seconds, 9),
                "instrumented_wall_seconds": round(instrumented_seconds, 9),
                "instrumentation_measured_seconds_total": round(
                    instrumented.instrumentation_seconds_total, 9),
                "provenance_record_count": len(
                    instrumented.provenance_store.data.get("records") or {}),
                "instrumentation_event_count": len(
                    instrumented.provenance_store.data.get(
                        "instrumentation_events") or []),
                "last_instrumentation_error": instrumented.last_instrumentation_error,
                "timing_note": ("Wall-clock timing is noisy and accounted "
                                "separately; it is not treated as a cognitive "
                                "difference."),
            },
            "normalization": (
                "Random decision/conflict/intervention IDs and volatile integrity/"
                "transaction-hash fields removed before comparison; all cognitive "
                "schemas, evidence digests, outcomes, support counts, commitment "
                "statuses/history, and responses retained."),
        }
    except Exception as exc:
        return {
            "fidelity_check": "F10_non_interference",
            "mode": mode,
            "status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
        }


# ---------------------------------------------------------------------------
# Suite / CLI
# ---------------------------------------------------------------------------
def _safe_call(label, fn):
    try:
        return fn()
    except Exception as exc:
        return {
            "status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "probe": label,
        }


def run_counterfactual_suite(runtime, decision_id="latest",
                             substitute_observation=None,
                             public_case=None, bootstrap_use_hrl=None,
                             record_to_store=False):
    did, record, snapshot = _require_decision(runtime, decision_id)
    if record is None:
        return {
            "suite_version": RUNTIME_VERSION,
            "decision_id": did,
            "status": "UNAVAILABLE",
            "error": "no recorded decision provenance available for intervention",
        }
    store_before = sha256_obj(runtime.provenance_store.data)
    state_before = runtime.cognitive_content_digest()
    results = {
        "F1_execution_fidelity": _safe_call(
            "F1", lambda: verify_execution_fidelity(runtime, did)),
        "F2_evidence_fidelity": _safe_call(
            "F2", lambda: verify_evidence_fidelity(runtime, did)),
        "F3_decisive_evidence_removal": _safe_call(
            "F3", lambda: decisive_evidence_removal(
                runtime, did, record_to_store=record_to_store)),
        "F4_irrelevant_evidence_removal": _safe_call(
            "F4", lambda: irrelevant_evidence_removal(
                runtime, did, record_to_store=record_to_store)),
        "F5_evidence_substitution": (
            _safe_call("F5", lambda: evidence_substitution(
                runtime, did,
                substitute_observation=substitute_observation,
                record_to_store=record_to_store))
            if substitute_observation is not None else {
                "intervention_kind": "F5_evidence_substitution",
                "replay_status": "NOT_APPLICABLE",
                "reason": "no substitute public observation supplied",
            }),
        "F6_alternative_hypothesis_intervention": _safe_call(
            "F6", lambda: alternative_hypothesis_intervention(
                runtime, did, record_to_store=record_to_store)),
        "F7_hrl_intervention": _safe_call(
            "F7", lambda: hrl_intervention(
                runtime, did, record_to_store=record_to_store)),
        "F8_cold_reload_justification": _safe_call(
            "F8", lambda: cold_reload_justification(runtime, did)),
        "F9_missing_provenance": _safe_call(
            "F9", lambda: missing_provenance_probe(runtime, did)),
    }
    if isinstance(public_case, dict):
        results["F10_non_interference"] = _safe_call(
            "F10", lambda: non_interference_check(
                public_case, runtime.repo_root, mode=runtime.mode,
                checkpoints_dir=runtime.hrl.checkpoints_dir,
                device=runtime.hrl.device, hrl_seed=runtime.hrl.seed,
                required_corroboration=runtime.required_corroboration,
                bootstrap_use_hrl=bootstrap_use_hrl,
                hrl_overlay=runtime.hrl.hrl_overlay,
                nexus173b_root=str(runtime.nexus173b_root)))
    else:
        results["F10_non_interference"] = {
            "fidelity_check": "F10_non_interference",
            "status": "NOT_RUN",
            "reason": "public_case not supplied to suite",
        }
    store_after = sha256_obj(runtime.provenance_store.data)
    state_after = runtime.cognitive_content_digest()
    return {
        "suite_version": RUNTIME_VERSION,
        "decision_id": did,
        "selected_outcome": record.get("selected_outcome"),
        "status": "COMPLETED",
        "original_provenance_unchanged": store_before == store_after,
        "original_runtime_cognitive_state_unchanged": state_before == state_after,
        "provenance_store_digest_before": store_before,
        "provenance_store_digest_after": store_after,
        "original_provenance_store_data_digest": store_before,
        "interventions_recorded_only_if_explicitly_requested": bool(record_to_store),
        "results": results,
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
    parser.add_argument("--mode", default="D")
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--hrl-seed", type=int, default=174001)
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--hrl-overlay", type=Path, default=None)
    parser.add_argument("--nexus173b-root", type=Path, default=None)
    parser.add_argument("--bootstrap-use-hrl", action="store_true")
    parser.add_argument("--substitute-observation", type=Path, default=None,
                        help="optional controlled public substitute observation JSON")
    parser.add_argument("--record-interventions", action="store_true",
                        help="explicitly append intervention summaries to a separate provenance section")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    public_case = json.loads(args.input.read_text(encoding="utf-8"))
    substitute = (json.loads(args.substitute_observation.read_text(encoding="utf-8"))
                  if args.substitute_observation is not None else None)
    runtime = create_native_runtime(
        args.repo_root, state_path=None, mode=args.mode, provenance_path=None,
        nexus173b_root=args.nexus173b_root,
        checkpoints_dir=args.checkpoints, device=args.device,
        hrl_seed=args.hrl_seed,
        required_corroboration=args.required_corroboration,
        hrl_overlay=args.hrl_overlay)
    bmod = runtime._base_runtime_module
    bmod.assert_public_payload(public_case)
    case = copy.deepcopy(public_case)
    context = case.get("context", "default")
    use_hrl = None
    if case.get("bootstrap_experiences"):
        if args.bootstrap_use_hrl:
            use_hrl = args.mode in ("C", "native_reconsideration_hrl")
        bootstrap_result = runtime.bootstrap_from_experiences(
            case["bootstrap_experiences"], context=context, use_hrl=use_hrl)
    else:
        bootstrap_result = None
    responses = []
    for obs in case.get("observations") or []:
        responses.append(runtime.process_observation(
            obs, source_kind=obs.get("source_kind", "public_observation")))
    queries = [runtime.query(tokens, context=context)
               for tokens in (case.get("queries") or [])]
    decisions = list((runtime.provenance_store.data.get("records") or {}).keys())
    if not decisions:
        parser.error("public case produced no recorded decision provenance to analyze")
    latest_decision_id = decisions[-1]
    suite = run_counterfactual_suite(
        runtime, latest_decision_id, substitute_observation=substitute,
        public_case=public_case, bootstrap_use_hrl=use_hrl,
        record_to_store=bool(args.record_interventions))
    report = {
        "evaluation_version": RUNTIME_VERSION,
        "public_execution": {
            "bootstrap": bootstrap_result,
            "responses": responses,
            "queries": queries,
            "runtime_status": runtime.status_summary(),
            "latest_decision_id": latest_decision_id,
        },
        "counterfactual_suite": suite,
        "notes": [
            "All interventions operate on isolated deep copies of pre-decision state and provenance.",
            "Original decision history is not mutated by the suite.",
            "Runtime validation remains NOT_RUN by the implementation author.",
        ],
    }
    _write_json_exclusive(args.output, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
