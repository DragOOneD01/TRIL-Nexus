#!/usr/bin/env python3
"""NEXUS-173-C instrumented native runtime and native self-justification access.

Wraps the preserved NEXUS-173-B ReconsiderationRuntime by subclassing it and
observing actual operation boundaries. It does not modify NEXUS-173-B, its
decision policy, R12, frozen checkpoints or M1-R2.
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
import os
import sys
import time
from pathlib import Path

from decision_provenance import (
    VERSION,
    PROVENANCE_SCHEMA_VERSION,
    DecisionProvenanceStore,
    ProvenanceError,
    build_justification,
    build_reassessment_justification,
    compute_justification_status,
    sha256_obj,
    validate_justification,
    validate_provenance_record,
)

DEFAULT_173B_STAGING = Path(r"D:\TRIL-Storage\Staging\NEXUS-173-B")
DEFAULT_REPO_ROOT = Path(r"F:\Project Wall-E\components\TRIL-Nexus")


class RuntimeBackendError(RuntimeError):
    pass


def resolve_173b_root(explicit=None, repo_root=None):
    candidates = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env = os.environ.get("NEXUS_173B_ROOT")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve().parent
    candidates.append(here.parent / "NEXUS-173-B")
    if repo_root is not None:
        candidates.append(Path(repo_root) / "NEXUS-173-B")
    candidates.append(DEFAULT_173B_STAGING)
    candidates.append(DEFAULT_REPO_ROOT / "NEXUS-173-B")
    for candidate in candidates:
        if (candidate / "reconsideration_runtime.py").is_file():
            return candidate.resolve()
    raise RuntimeBackendError(
        "NEXUS-173-B implementation not found; candidates: " +
        ", ".join(str(x) for x in candidates))


def load_173b_module(nexus173b_root):
    """Load the frozen NEXUS-173-B runtime by explicit path, without editing it."""
    root = Path(nexus173b_root).resolve()
    source = root / "reconsideration_runtime.py"
    if not source.is_file():
        raise RuntimeBackendError(f"NEXUS-173-B runtime source missing: {source}")
    module_name = "_nexus173c_b_reconsideration_runtime"
    existing = sys.modules.get(module_name)
    if existing is not None:
        existing_file = getattr(existing, "__file__", None)
        if existing_file and Path(existing_file).resolve() == source:
            if getattr(existing, "VERSION", None) != "NEXUS-173-B":
                raise RuntimeBackendError(
                    "unexpected NEXUS-173-B runtime version: "
                    f"{getattr(existing, 'VERSION', None)}")
            return existing
        del sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, str(source))
    if spec is None or spec.loader is None:
        raise RuntimeBackendError(f"cannot load NEXUS-173-B runtime: {source}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    if getattr(mod, "VERSION", None) != "NEXUS-173-B":
        raise RuntimeBackendError(
            f"unexpected NEXUS-173-B runtime version: {getattr(mod, 'VERSION', None)}")
    return mod


def _evidence_entry(record, relation=None):
    entry = {
        "evidence_id": record.get("evidence_id"),
        "evidence_digest": record.get("evidence_digest"),
        "context_key": record.get("context_key"),
        "structural_status": record.get("structural_status"),
        "observation_type": record.get("observation_type"),
        "tokens": copy.deepcopy(record.get("tokens")),
        "before": copy.deepcopy(record.get("before")),
        "after": copy.deepcopy(record.get("after")),
        "source_kind": record.get("source_kind"),
        "repeat_count": record.get("repeat_count"),
        "duplicate_of": record.get("duplicate_of"),
    }
    if relation is not None:
        entry["relation"] = relation
    return entry


def _candidate_summary(ev):
    return {
        "candidate_id": ev.get("candidate_id"),
        "signature": ev.get("signature"),
        "source": ev.get("source"),
        "hypothesis": copy.deepcopy(ev.get("hypothesis")),
        "support_count": ev.get("support_count"),
        "contradiction_count": ev.get("contradiction_count"),
        "unknown_count": ev.get("unknown_count"),
        "support_evidence_ids": list(ev.get("support_evidence_ids") or []),
        "contradiction_evidence_ids": list(ev.get("contradiction_evidence_ids") or []),
        "unknown_evidence_ids": list(ev.get("unknown_evidence_ids") or []),
        "relations": dict(ev.get("relations") or {}),
        "full_verifier_status": ev.get("full_verifier_status"),
        "full_verifier_anchors": list(ev.get("full_verifier_anchors") or []),
        "full_verifier_failures": list(ev.get("full_verifier_failures") or []),
    }


class InstrumentedReconsiderationRuntime(object):
    """Factory/base that subclasses the preserved NEXUS-173-B runtime at import time."""

    @classmethod
    def create_class(cls, nexus173b_root):
        bmod = load_173b_module(nexus173b_root)
        BaseRuntime = bmod.ReconsiderationRuntime

        class InstrumentedRuntime(BaseRuntime):
            """Observes actual B operation boundaries and records provenance."""

            def __init__(self, repo_root, state_path=None, mode="C",
                         provenance_path=None, nexus173b_root=None,
                         checkpoints_dir=None, device="cpu", hrl_seed=174001,
                         required_corroboration=2, hrl_overlay=None):
                self.nexus173b_root = Path(nexus173b_root) if nexus173b_root else resolve_173b_root(None, repo_root)
                self._base_runtime_module = bmod
                super().__init__(
                    repo_root, state_path=state_path, mode=mode,
                    checkpoints_dir=checkpoints_dir, device=device,
                    hrl_seed=hrl_seed,
                    required_corroboration=required_corroboration,
                    hrl_overlay=hrl_overlay)
                if provenance_path is None:
                    if state_path is not None:
                        provenance_path = Path(state_path).with_name(
                            "decision_provenance.json")
                self.provenance_path = Path(provenance_path) if provenance_path else None
                self._active_trace = None
                self.last_instrumentation_error = None
                self.instrumentation_seconds_total = 0.0
                try:
                    self.provenance_store = DecisionProvenanceStore(self.provenance_path)
                    self._provenance_loaded_on_start = self.provenance_store.loaded_from_disk
                except Exception as exc:
                    # Corrupted/invalid provenance must not change B-native
                    # decisions. Keep an in-memory empty store without a path so
                    # the damaged file is not overwritten; justification will
                    # honestly report UNAVAILABLE/insufficient provenance.
                    self.last_instrumentation_error = (
                        f"provenance_store_load_failed: {type(exc).__name__}: {exc}")
                    self.provenance_store = DecisionProvenanceStore(None)
                    self._provenance_loaded_on_start = False
                self._pending_pre_observation_bundle = None

            # -------- persistence -------------------------------------------------
            def load_state(self, path=None):
                super().load_state(path)
                target = self.provenance_path
                if target is None and path is not None:
                    target = Path(path).with_name("decision_provenance.json")
                try:
                    if target is not None and Path(target).is_file():
                        self.provenance_store = DecisionProvenanceStore(target)
                        self.provenance_path = Path(target)
                        self._provenance_loaded_on_start = True
                    else:
                        self.provenance_store = DecisionProvenanceStore(
                            self.provenance_path if self.provenance_path else None)
                        self._provenance_loaded_on_start = False
                except Exception as exc:
                    self.last_instrumentation_error = (
                        f"provenance_store_load_failed: {type(exc).__name__}: {exc}")
                    self.provenance_store = DecisionProvenanceStore(None)
                    self._provenance_loaded_on_start = False
                return self

            def save_state(self, path=None):
                bundle = super().save_state(path)
                try:
                    if self.provenance_store is not None and self.provenance_store.path:
                        self.provenance_store.save()
                except Exception as exc:
                    self.last_instrumentation_error = (
                        f"provenance_store_save_failed: {type(exc).__name__}: {exc}")
                return bundle

            # -------- actual operation-boundary instrumentation -------------------
            def _run_operation(self, name, work):
                trace = self._active_trace
                pre_bundle = None
                if trace is not None and name == "commit_update":
                    # Capture actual pre-decision state before NEXUS-173-B commits.
                    pre_bundle = copy.deepcopy(self._bundle())
                if trace is not None:
                    trace.setdefault("ops", {})
                try:
                    result = super()._run_operation(name, work)
                except Exception as exc:
                    if trace is not None:
                        trace["ops"][name] = {
                            "operation": name, "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    raise
                if trace is not None:
                    entry = {"operation": name, "status": "completed"}
                    if name == "contextualize_evidence":
                        entry["result"] = copy.deepcopy(result)
                    elif name == "deduplicate_evidence":
                        entry["result"] = copy.deepcopy(result)
                        entry["unique_evidence_records"] = copy.deepcopy(
                            work.get("unique_evidence_records") or [])
                    elif name == "assess_evidence":
                        entry["result"] = copy.deepcopy(result)
                    elif name == "generate_alternatives":
                        entry["candidates"] = copy.deepcopy(work.get("candidates") or [])
                        entry["generation_trace"] = copy.deepcopy(work.get("generation_trace"))
                        entry["result_summary"] = copy.deepcopy({
                            "candidate_count": len(work.get("candidates") or []),
                        })
                    elif name == "verify_alternatives":
                        entry["result"] = copy.deepcopy(result)
                    elif name == "reconsider":
                        entry["result"] = copy.deepcopy(result)
                    elif name == "commit_update":
                        entry["result"] = copy.deepcopy(result)
                        trace["pre_bundle"] = pre_bundle
                        trace["commit_result"] = copy.deepcopy(result)
                    trace["ops"][name] = entry
                return result

            def _run_reconsideration_cycle(self, conflict):
                calls_before = self.hrl.calls()
                pending_pre_obs = getattr(self, "_pending_pre_observation_bundle", None)
                trace = {
                    "conflict": copy.deepcopy(conflict),
                    "ops": {},
                    "calls_before": calls_before,
                    "pre_observation_bundle": copy.deepcopy(pending_pre_obs),
                    "pre_bundle": None,
                    "instrumentation_started": time.perf_counter(),
                }
                self._active_trace = trace
                try:
                    decision = super()._run_reconsideration_cycle(conflict)
                except Exception:
                    self._active_trace = None
                    raise
                try:
                    calls_after = self.hrl.calls()
                    provenance_started = time.perf_counter()
                    try:
                        record = self._build_decision_provenance(
                            decision, conflict, trace, calls_before, calls_after)
                        pre_snapshot = self._decision_snapshot(
                            decision, conflict, trace)
                        # Record provenance separately; instrumentation failure must
                        # never change the already-computed B-native decision.
                        try:
                            self.provenance_store.record_decision(record, pre_snapshot)
                        except Exception as exc:
                            self.last_instrumentation_error = (
                                f"provenance_record_failed: {type(exc).__name__}: {exc}")
                            self.provenance_store.record_instrumentation_event({
                                "event": "provenance_record_failed",
                                "decision_id": record.get("decision_id"),
                                "error": self.last_instrumentation_error,
                            })
                    except Exception as exc:
                        self.last_instrumentation_error = (
                            f"provenance_build_failed: {type(exc).__name__}: {exc}")
                    overhead = time.perf_counter() - provenance_started
                finally:
                    self._active_trace = None
                try:
                    self.instrumentation_seconds_total += overhead
                    self.provenance_store.record_instrumentation_event({
                        "event": "reconsideration_cycle_instrumented",
                        "decision_id": decision.get("decision_id"),
                        "overhead_seconds": round(overhead, 9),
                        "instrumentation_total_seconds": round(
                            self.instrumentation_seconds_total, 9),
                    })
                except Exception:
                    pass
                return decision

            # -------- native provenance construction ------------------------------
            @staticmethod
            def _decision_snapshot(decision, conflict, trace):
                pre_obs = trace.get("pre_observation_bundle")
                pre_commit = trace.get("pre_bundle")
                return {
                    "snapshot_kind": "nexus-173c-pre-decision-snapshot/1",
                    "decision_id": decision.get("decision_id"),
                    "conflict": copy.deepcopy(conflict),
                    "captured_before_observation_bundle": copy.deepcopy(pre_obs),
                    "captured_before_commit_bundle": copy.deepcopy(pre_commit),
                }

            def _build_decision_provenance(self, decision, conflict, trace,
                                           calls_before, calls_after):
                ops = trace.get("ops") or {}
                pre_observation = trace.get("pre_observation_bundle") or {}
                pre_bundle = trace.get("pre_bundle") or {}
                pre_state = pre_bundle.get("state") or self.state
                initial_state = (pre_observation.get("state")
                                 if pre_observation else pre_state)
                post_state = self.state
                post_r12 = self.r12.journal()
                evidence_map = pre_state.get("evidence") or {}
                evidence_order = pre_state.get("evidence_order") or []
                assessment = (ops.get("assess_evidence") or {}).get("result") or decision.get("assessment") or {}
                dedup = (ops.get("deduplicate_evidence") or {}).get("result") or {}
                gen_entry = ops.get("generate_alternatives") or {}
                generated_candidates = gen_entry.get("candidates") or []
                generation_trace = gen_entry.get("generation_trace") or decision.get("generation_trace") or {}
                verify = (ops.get("verify_alternatives") or {}).get("result") or {}
                evaluations = verify.get("evaluations") or []
                if not evaluations:
                    if decision.get("selected_candidate"):
                        evaluations = [decision["selected_candidate"]] + list(
                            decision.get("rejected_alternatives") or [])
                    else:
                        evaluations = list(decision.get("candidates") or [])
                commit_op = (ops.get("commit_update") or {}).get("result") or decision
                selected_eval = decision.get("selected_candidate")
                prior = conflict.get("prior")
                prior_key = decision.get("prior_key") or (prior or {}).get("schema_key")
                selected_id = decision.get("selected_candidate_id")
                outcome = decision.get("outcome")
                selection = copy.deepcopy(decision.get("selection") or {})
                hrl_trace = copy.deepcopy(decision.get("hrl_trace") or selection.get("hrl_trace") or {})
                policy_trace = copy.deepcopy(decision.get("policy") or {})
                operation_events = copy.deepcopy(decision.get("operation_events") or [])
                if not operation_events:
                    operation_events = [
                        {"operation": name,
                         "status": (ops.get(name) or {}).get("status"),
                         "trace": ops.get(name)}
                        for name in ops
                    ]
                observations_available = [
                    _evidence_entry(evidence_map[eid]) for eid in evidence_order
                    if eid in evidence_map
                ]
                # Evidence considered / excluded with actual reasons.
                dispositions = list(assessment.get("evidence_dispositions") or [])
                considered_ids = list(dedup.get("unique_evidence_ids") or [
                    d.get("evidence_id") for d in dispositions
                    if d.get("disposition") == "VALID_STRUCTURAL"
                ])
                considered_entries = []
                relation_map = {}
                for ev in evaluations:
                    for cid, relations in (ev.get("relations") or {}).items():
                        relation_map.setdefault(cid, {})[ev.get("candidate_id")] = relations
                for eid in considered_ids:
                    rec = evidence_map.get(eid)
                    if rec:
                        entry = _evidence_entry(rec)
                        if eid in relation_map:
                            entry["relations_by_candidate"] = relation_map[eid]
                        considered_entries.append(entry)
                excluded_entries = []
                for disposition in dispositions:
                    if disposition.get("disposition") != "VALID_STRUCTURAL":
                        excluded_entries.append({
                            "evidence_id": disposition.get("evidence_id"),
                            "evidence_digest": disposition.get("evidence_digest"),
                            "context_key": disposition.get("context_key"),
                            "reason": disposition.get("disposition"),
                            "detail": copy.deepcopy(disposition.get("detail")),
                            "source": "native_evidence_assessment",
                        })
                duplicates_collapsed = list(dedup.get("duplicates_collapsed") or [])
                for eid in duplicates_collapsed:
                    rec = evidence_map.get(eid)
                    if rec:
                        excluded_entries.append({
                            "evidence_id": eid,
                            "evidence_digest": rec.get("evidence_digest"),
                            "context_key": rec.get("context_key"),
                            "reason": "DUPLICATE_CONTENT_CONTEXT_COLLAPSED",
                            "detail": "same content/context as a considered evidence item; not double-counted",
                            "source": "native_evidence_deduplication",
                        })
                for eid in evidence_order:
                    rec = evidence_map.get(eid) or {}
                    if rec.get("duplicate_of"):
                        excluded_entries.append({
                            "evidence_id": eid,
                            "evidence_digest": rec.get("evidence_digest"),
                            "context_key": rec.get("context_key"),
                            "reason": "DUPLICATE_OF_%s" % rec.get("duplicate_of"),
                            "detail": "repeat/duplicate evidence; no extra support weight",
                            "source": "native_evidence_idempotency",
                        })
                # Supporting/contradictory evidence relative to the recorded decision.
                prior_eval = decision.get("prior_evaluation")
                supp_ids = []
                contra_ids = []
                if outcome == "RETAIN" and prior_eval:
                    supp_ids = list(prior_eval.get("support_evidence_ids") or [])
                    contra_ids = list(prior_eval.get("contradiction_evidence_ids") or [])
                elif outcome == "REVISE" and selected_eval:
                    supp_ids = list(selected_eval.get("support_evidence_ids") or [])
                    contra_ids = list(selected_eval.get("contradiction_evidence_ids") or [])
                elif outcome == "RETRACT" and prior_eval:
                    supp_ids = list(prior_eval.get("contradiction_evidence_ids") or [])
                    contra_ids = list(prior_eval.get("support_evidence_ids") or [])
                elif outcome in ("ABSTAIN", "REQUEST_EVIDENCE"):
                    # No conclusion supporting evidence is claimed; contradictory
                    # evidence is shown per candidate evaluations below.
                    supp_ids = []
                    contra_ids = []
                supporting_evidence = [
                    _evidence_entry(evidence_map[eid], relation="SUPPORTING_RECORDED_OUTCOME")
                    for eid in supp_ids if eid in evidence_map
                ]
                contradictory_evidence = [
                    _evidence_entry(evidence_map[eid], relation="CONTRADICTORY_TO_RECORDED_OUTCOME")
                    for eid in contra_ids if eid in evidence_map
                ]
                evaluated_alternatives = []
                for ev in evaluations:
                    item = _candidate_summary(ev)
                    item["selected"] = (ev.get("candidate_id") == selected_id)
                    if not item["selected"]:
                        item["rejection_reason"] = (
                            "not_selected_by_recorded_evidence_support_or_native_selection")
                    evaluated_alternatives.append(item)
                verification_results = [
                    _candidate_summary(ev) for ev in evaluations
                ]
                hypotheses_generated = [
                    {
                        "candidate_id": c.get("candidate_id"),
                        "signature": c.get("signature"),
                        "source": c.get("source"),
                        "hypothesis": copy.deepcopy(c.get("hypothesis")),
                    } for c in generated_candidates
                ]
                if not hypotheses_generated:
                    hypotheses_generated = [
                        {"candidate_id": a.get("candidate_id"),
                         "signature": a.get("signature"),
                         "source": a.get("source"),
                         "hypothesis": copy.deepcopy(a.get("hypothesis"))}
                        for a in evaluations
                    ]
                # Previous/current commitment and statuses. "At decision start"
                # uses the state captured before the triggering observation when
                # available, not the post-conflict unresolved marker.
                pre_status = initial_state.get("commitment_status") or {}
                pre_unresolved = initial_state.get("unresolved") or {}
                conflict_status = pre_state.get("commitment_status") or {}
                post_status = post_state.get("commitment_status") or {}
                post_unresolved = post_state.get("unresolved") or {}
                prev_commitment = {
                    "schema_key": prior_key,
                    "schema": copy.deepcopy((prior or {}).get("schema")),
                    "contexts": list((prior or {}).get("contexts") or []),
                    "status_at_decision_start": pre_status.get(str(prior_key)),
                    "unresolved_at_decision_start": copy.deepcopy(
                        pre_unresolved.get(str(prior_key))),
                    "status_after_conflict_registration": conflict_status.get(
                        str(prior_key)),
                }
                new_key = decision.get("new_schema_key")
                current_key = new_key or prior_key
                current_schema = None
                for schema in self.r12.schemas.values():
                    if str(schema_key_str(self.r12_mod, schema)) == str(current_key):
                        current_schema = copy.deepcopy(schema)
                        break
                current_commitment = {
                    "schema_key": current_key,
                    "schema": current_schema,
                    "status": post_status.get(str(current_key)),
                    "prior_status_after_decision": post_status.get(str(prior_key)),
                    "unresolved": copy.deepcopy(post_unresolved.get(str(prior_key))),
                    "selected_candidate_id": selected_id,
                }
                native_commit = decision.get("native_commit") or (
                    (ops.get("commit_update") or {}).get("result") or {}).get("native_commit")
                # HRL participation (actual calls/traces only).
                hrl_selected = bool(
                    selected_id and selection.get("hrl_status") == "HRL_SELECTED")
                planner_ops = []
                for event in operation_events:
                    planner = (event or {}).get("planner")
                    if isinstance(planner, dict):
                        planner_ops.append({
                            "operation": (event or {}).get("operation"),
                            "planner_status": planner.get("status"),
                            "hrl_decision": planner.get("hrl_decision"),
                            "selected": planner.get("selected"),
                            "ready": planner.get("ready"),
                            "calls_delta": planner.get("calls_delta"),
                            "policy_order_fallback": planner.get("policy_order_fallback"),
                        })
                hrl_participation = {
                    "enabled": bool(self.hrl.enabled),
                    "status": self.hrl.status,
                    "called": bool(int(calls_after) > int(calls_before)),
                    "calls_before": int(calls_before),
                    "calls_after": int(calls_after),
                    "calls_delta": int(calls_after) - int(calls_before),
                    "selection_status": selection.get("hrl_status"),
                    "selected_candidate_id": selected_id if hrl_selected else None,
                    "selection_used_for_outcome": hrl_selected,
                    "planner_traces": planner_ops,
                    "no_decision_required_reason": (
                        None if hrl_selected else
                        ("hrl_disabled_or_not_initialized" if not self.hrl.enabled else
                         "no_unique_hrl_selection_or_unique_admissible_candidate")),
                    "failure_or_tie_status": selection.get("hrl_status"),
                    "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    "causally_decisive": None,
                    "selection_ref": decision.get("decision_id"),
                }
                # Final-outcome mechanism attribution from actual trace.
                if decision.get("cycle_status"):
                    final_mechanism = (
                        "RECONSIDERATION_CYCLE_INTEGRITY_FAILURE_FALLBACK:"
                        f"{decision.get('cycle_status')}")
                elif hrl_selected:
                    final_mechanism = (
                        "HRL_FRONTIER_SELECTED_AMONG_EVIDENCE_ADMISSIBLE_CANDIDATES"
                        "_THEN_NATIVE_EVIDENCE_POLICY_MAPPED_OUTCOME")
                elif decision.get("operation") == "evidence_quality_gate":
                    final_mechanism = "NATIVE_EVIDENCE_QUALITY_GATE_POLICY"
                else:
                    final_mechanism = (
                        "NATIVE_EVIDENCE_VERIFICATION_AND_SUPPORT_POLICY"
                        "_WITH_R12_COMMITMENT_OPERATIONS")
                op_completed = {
                    name: (ops.get(name) or {}).get("status") == "completed"
                    for name in ("generate_alternatives", "verify_alternatives",
                                 "reconsider", "commit_update")
                }
                decision_mechanisms = [
                    {
                        "mechanism_id": "R12.DiscoveryRuntime.observe_acquire",
                        "role": "CONFLICT_DETECTION",
                        "participated": True,
                        "evidence_refs": [conflict.get("conflict_id")],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    },
                    {
                        "mechanism_id": "R12.HypothesisGenerator.generate",
                        "role": "ALTERNATIVE_GENERATION",
                        "participated": bool(op_completed["generate_alternatives"]),
                        "evidence_refs": [c.get("candidate_id") for c in generated_candidates],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    },
                    {
                        "mechanism_id": "R12.ObservableVerifier.verify",
                        "role": "CANDIDATE_EVIDENCE_VERIFICATION",
                        "participated": bool(op_completed["verify_alternatives"]),
                        "evidence_refs": [v.get("candidate_id") for v in verification_results],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    },
                    {
                        "mechanism_id": "NEXUS-173-B.evidence_support_policy",
                        "role": "OUTCOME_POLICY_MAPPING",
                        "participated": bool(op_completed["reconsider"]),
                        "evidence_refs": [decision.get("decision_id")],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    },
                    {
                        "mechanism_id": "R12.DiscoveryRuntime.retract/discover_fixed",
                        "role": "NATIVE_COMMITMENT_UPDATE",
                        "participated": bool(op_completed["commit_update"]
                                             and outcome in ("RETRACT", "REVISE")),
                        "evidence_refs": [decision.get("decision_id")],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    },
                    {
                        "mechanism_id": "HRL.Frontier.Selector/Planner",
                        "role": "CANDIDATE_SELECTION_OR_OPERATION_PLANNING",
                        "participated": bool(hrl_participation["called"] or planner_ops),
                        "evidence_refs": [decision.get("decision_id")],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                        "role_result": hrl_participation["selection_status"],
                    },
                ]
                remaining_uncertainty = {
                    "reason": decision.get("reason"),
                    "evidence_need": list(decision.get("evidence_need") or []),
                    "assessment_counts": {
                        "applicable_evidence_count": assessment.get("applicable_evidence_count"),
                        "invalid_evidence_count": assessment.get("invalid_evidence_count"),
                        "ambiguous_evidence_count": assessment.get("ambiguous_evidence_count"),
                        "insufficient_evidence_count": assessment.get("insufficient_evidence_count"),
                        "different_context_evidence_count": assessment.get("different_context_evidence_count"),
                    },
                    "evidence_support_counts": {
                        "prior_support": (prior_eval or {}).get("support_count"),
                        "prior_contradiction": (prior_eval or {}).get("contradiction_count"),
                        "selected_support": (selected_eval or {}).get("support_count"),
                        "selected_contradiction": (selected_eval or {}).get("contradiction_count"),
                    },
                    "selection_status": selection.get("selection_status"),
                    "hrl_status": selection.get("hrl_status"),
                    "unresolved_record": copy.deepcopy(
                        post_unresolved.get(str(prior_key))),
                    "evidence_need_explicit": list(decision.get("evidence_need") or []),
                }
                reconsideration_conditions = self._generic_reconsideration_conditions(
                    outcome, decision.get("reason"), decision.get("evidence_need"),
                    decision.get("decision_id"))
                pre_obs_sha = (pre_observation.get("integrity_sha256")
                               if pre_observation else None)
                pre_commit_sha = (pre_bundle.get("integrity_sha256")
                                  if trace.get("pre_bundle") else None)
                references = {
                    "decision_id": decision.get("decision_id"),
                    "conflict_id": conflict.get("conflict_id"),
                    "objective_id": conflict.get("conflict_id"),
                    "evidence_ids": [e.get("evidence_id") for e in considered_entries],
                    "supporting_evidence_ids": [e.get("evidence_id") for e in supporting_evidence],
                    "contradictory_evidence_ids": [e.get("evidence_id") for e in contradictory_evidence],
                    "excluded_evidence_ids": [e.get("evidence_id") for e in excluded_entries],
                    "candidate_ids": [a.get("candidate_id") for a in evaluated_alternatives],
                    "prior_schema_key": prior_key,
                    "current_schema_key": current_key,
                    "transaction_sequence": commit_op.get("transaction_sequence"),
                    "pre_decision_snapshot_ref": f"snapshot:{decision.get('decision_id')}",
                    "pre_decision_bundle_sha256": pre_obs_sha or pre_commit_sha,
                    "pre_observation_bundle_sha256": pre_obs_sha,
                    "pre_commit_bundle_sha256": pre_commit_sha,
                    "r12_journal_schema_keys": sorted(
                        str(schema_key_str(self.r12_mod, s))
                        for s in self.r12.schemas.values()),
                    "provenance_store_ref": str(self.provenance_path) if self.provenance_path else None,
                }
                record = {
                    "schema_version": PROVENANCE_SCHEMA_VERSION,
                    "runtime_version": VERSION,
                    "reference_runtime": "NEXUS-173-B",
                    "decision_id": decision.get("decision_id"),
                    "objective": {
                        "type": "epistemic_reconsideration",
                        "conflict_id": conflict.get("conflict_id"),
                        "evidence_id": conflict.get("evidence_id"),
                        "evidence_digest": conflict.get("evidence_digest"),
                        "context_key": conflict.get("context_key"),
                        "prior_schema_key": prior_key,
                        "description": (
                            "Reconsider a previously established R12 commitment in "
                            "response to a conflicting public observation."
                        ),
                    },
                    "previous_commitment": prev_commitment,
                    "current_commitment": current_commitment,
                    "observations_available": observations_available,
                    "evidence_considered": considered_entries,
                    "excluded_evidence": excluded_entries,
                    "conflicts_detected": [copy.deepcopy(conflict)],
                    "hypotheses_generated": hypotheses_generated,
                    "evaluated_alternatives": evaluated_alternatives,
                    "verification_results": verification_results,
                    "executed_cognitive_operations": operation_events,
                    "operation_trace": [
                        {
                            "operation": name,
                            "status": (ops.get(name) or {}).get("status"),
                            "order": index,
                        } for index, name in enumerate(ops)
                    ],
                    "decision_mechanisms": decision_mechanisms,
                    "hrl_participation": hrl_participation,
                    "deterministic_policy_participation": {
                        "participated": bool(op_completed["reconsider"]),
                        "policy_id": "nexus-173b-evidence-support-and-corroboration-policy",
                        "version": "NEXUS-173-B inherited unchanged",
                        "outcome": outcome,
                        "outcome_mapping_reason": decision.get("reason"),
                        "policy_parameters": policy_trace,
                        "selection": selection,
                        "evidence_need": list(decision.get("evidence_need") or []),
                        "integrity_failure_fallback": bool(
                            decision.get("cycle_status")),
                    },
                    "selected_candidate": copy.deepcopy(selected_eval),
                    "selected_outcome": outcome,
                    "commitment_changes": {
                        "changed": bool(decision.get("commitment_changed")),
                        "outcome": outcome,
                        "prior_schema_key": prior_key,
                        "new_schema_key": new_key,
                        "current_schema_key": current_key,
                        "native_commit": copy.deepcopy(native_commit),
                        "transaction_sequence": commit_op.get("transaction_sequence"),
                    },
                    "remaining_uncertainty": remaining_uncertainty,
                    "reconsideration_conditions": reconsideration_conditions,
                    "provenance_references": references,
                    "decision_basis": {
                        "summary": (
                            f"Recorded {outcome}: {decision.get('reason')} "
                            f"(decision {decision.get('decision_id')})."
                        ),
                        "summary_references": [decision.get("decision_id")],
                        "final_outcome_mechanism": final_mechanism,
                        "selection_mechanism_status": selection.get("selection_status"),
                        "hrl_selected_candidate": bool(hrl_selected),
                    },
                    "provenance_categories": {
                        "available_at_decision_time": [
                            e.get("evidence_id") for e in observations_available],
                        "examined_by_learner": [e.get("evidence_id") for e in considered_entries],
                        "used_by_decision_mechanism": [e.get("evidence_id") for e in considered_entries],
                        "causally_decisive_by_intervention": [],
                        "causal_role_unknown_or_not_established": [e.get("evidence_id")
                                                                   for e in observations_available],
                        "causal_status": "NOT_LABELLED_DECISIVE_WITHOUT_INTERVENTION",
                    },
                    "supporting_evidence": supporting_evidence,
                    "contradictory_evidence": contradictory_evidence,
                    "decision": outcome,
                    "decision_basis_note": (
                        "Supporting/contradictory evidence are evidence-relation records "
                        "for the selected outcome; causal decisiveness is not inferred "
                        "from presence or examination and requires separate intervention."
                    ),
                    "schema_version_decision": "nexus-173c-decision-provenance/1",
                    "provenance_origin": "LIVE_NATIVE_EXECUTION",
                    "provenance_status": "RECORDED_AT_ACTUAL_OPERATION_BOUNDARIES",
                    "instrumentation": {
                        "overhead_seconds": round(
                            time.perf_counter() - trace.get("instrumentation_started",
                                                            time.perf_counter()), 9),
                        "method": "subclass observation hooks; B decision policy unchanged",
                    },
                    "limitations": [
                        "Causal status is unknown until separate counterfactual intervention.",
                        "Provenance records actual B/173-C execution; no post-hoc fictional history.",
                    ],
                }
                status, missing_req, missing_opt, notes = compute_justification_status(record)
                record["provenance_completeness"] = status
                record["provenance_completeness_detail"] = {
                    "missing_required": missing_req,
                    "missing_optional": missing_opt,
                    "notes": notes,
                }
                return record

            @staticmethod
            def _generic_reconsideration_conditions(outcome, reason, evidence_need,
                                                    decision_id):
                refs = [decision_id]
                if outcome == "RETAIN":
                    conditions = [
                        "New independent, corroborated public contradictory evidence "
                        "could reopen the commitment under the recorded evidence policy.",
                    ]
                elif outcome in ("REVISE", "RETRACT"):
                    conditions = [
                        "New corroborated public evidence supporting the prior or another "
                        "alternative could justify another reconsideration.",
                        "A later persisted-context change or independent verification "
                        "could reopen the commitment.",
                    ]
                elif outcome in ("ABSTAIN", "REQUEST_EVIDENCE"):
                    conditions = [
                        "Additional applicable public evidence discriminating tied or "
                        "insufficient candidates could justify a decision.",
                        "Explicit public evidence matching the recorded evidence_need: " +
                        ", ".join(str(x) for x in (evidence_need or [])) + ".",
                    ]
                else:
                    conditions = [
                        "New applicable public evidence matching the recorded reason "
                        "could justify further reconsideration.",
                    ]
                return [
                    {"condition": text, "basis_references": refs,
                     "traceable": True, "origin": "recorded_policy_and_uncertainty"}
                    for text in conditions
                ]

            # -------- native self-justification access -----------------------------
            def justify(self, decision_id, request_kind="why_decision",
                        later_reassessment=False):
                origin = ("COLD_RELOAD_LOADED_PROVENANCE"
                          if self._provenance_loaded_on_start
                          else "LIVE_IN_MEMORY_OR_FILE_PROVENANCE")
                return build_justification(
                    self.provenance_store, decision_id,
                    request_kind=request_kind,
                    later_reassessment=later_reassessment,
                    provenance_origin=origin)

            def justify_reassessment(self, decision_id, interventions=None):
                origin = ("COLD_RELOAD_LOADED_PROVENANCE"
                          if self._provenance_loaded_on_start
                          else "LIVE_IN_MEMORY_OR_FILE_PROVENANCE")
                return build_reassessment_justification(
                    self.provenance_store, decision_id,
                    interventions=interventions,
                    provenance_origin=origin)

            def provenance_record(self, decision_id):
                return self.provenance_store.get_record(decision_id)

            def provenance_snapshot(self, decision_id):
                return self.provenance_store.get_snapshot(decision_id)

            def provenance_decisions(self):
                return sorted(self.provenance_store.data.get("records", {}).keys())

            # -------- process observation wrapper for quality-gate provenance -----
            def process_observation(self, observation, source_kind="public_observation",
                                    auto_reconsider=True):
                pre_observation_bundle = copy.deepcopy(self._bundle())
                previous_pending = getattr(
                    self, "_pending_pre_observation_bundle", None)
                self._pending_pre_observation_bundle = pre_observation_bundle
                try:
                    result = super().process_observation(
                        observation, source_kind=source_kind,
                        auto_reconsider=auto_reconsider)
                finally:
                    self._pending_pre_observation_bundle = previous_pending
                decision = result.get("decision") if isinstance(result, dict) else None
                is_quality_gate = bool(
                    isinstance(decision, dict)
                    and (result.get("action") ==
                         "evidence_quality_gate_no_cognitive_update"
                         or decision.get("operation") == "evidence_quality_gate"))
                if (is_quality_gate and decision.get("decision_id")):
                    did = str(decision["decision_id"])
                    if self.provenance_store.get_record(did) is None:
                        try:
                            snapshot = {
                                "snapshot_kind": "nexus-173c-pre-decision-snapshot/1",
                                "decision_id": did,
                                "conflict": None,
                                "captured_before_observation_bundle":
                                    copy.deepcopy(pre_observation_bundle),
                                "captured_before_commit_bundle": None,
                                "captured_after_decision_bundle":
                                    copy.deepcopy(self._bundle()),
                                "note": (
                                    "Quality gate does not change commitments; "
                                    "after-decision bundle is recorded only for "
                                    "evidence-availability fidelity checks."),
                            }
                            record = self._build_quality_gate_provenance(
                                result, decision, observation, pre_observation_bundle)
                            self.provenance_store.record_decision(record, snapshot)
                        except Exception as exc:
                            self.last_instrumentation_error = (
                                f"quality_gate_provenance_failed: "
                                f"{type(exc).__name__}: {exc}")
                return result

            def _build_quality_gate_provenance(self, result, decision, observation,
                                               pre_observation_bundle=None):
                ctx = decision.get("context_key", "default")
                evidence_id = decision.get("evidence_id")
                exclusions = [{
                    "evidence_id": evidence_id,
                    "evidence_digest": decision.get("evidence_digest"),
                    "context_key": ctx,
                    "reason": decision.get("reason"),
                    "detail": "structural evidence quality gate; no cognitive update",
                    "source": "native_evidence_quality_gate",
                }]
                did = decision.get("decision_id")
                record = {
                    "schema_version": PROVENANCE_SCHEMA_VERSION,
                    "runtime_version": VERSION,
                    "reference_runtime": "NEXUS-173-B",
                    "decision_id": did,
                    "objective": {
                        "type": "observation_evidence_quality_gate",
                        "conflict_id": None,
                        "evidence_id": evidence_id,
                        "evidence_digest": decision.get("evidence_digest"),
                        "context_key": ctx,
                        "description": "Hold ambiguous/invalid observation before cognitive update.",
                    },
                    "previous_commitment": None,
                    "current_commitment": None,
                    "observations_available": [
                        _evidence_entry(r) for r in (self.state.get("evidence") or {}).values()
                        if isinstance(r, dict)
                    ],
                    "evidence_considered": [],
                    "excluded_evidence": exclusions,
                    "conflicts_detected": [],
                    "hypotheses_generated": [],
                    "evaluated_alternatives": [],
                    "verification_results": [],
                    "executed_cognitive_operations": [{
                        "operation": "evidence_quality_gate",
                        "status": "completed",
                        "planner": None,
                        "result_summary": {"outcome": decision.get("outcome")},
                    }],
                    "operation_trace": [{
                        "operation": "evidence_quality_gate",
                        "status": "completed",
                        "order": 0,
                    }],
                    "decision_mechanisms": [{
                        "mechanism_id": "NEXUS-173-B.evidence_quality_gate",
                        "role": "EVIDENCE_QUALITY_HOLD",
                        "participated": True,
                        "evidence_refs": [evidence_id],
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                    }],
                    "hrl_participation": {
                        "enabled": bool(self.hrl.enabled),
                        "status": self.hrl.status,
                        "called": False,
                        "calls_before": self.hrl.calls(),
                        "calls_after": self.hrl.calls(),
                        "calls_delta": 0,
                        "selection_status": "NO_DECISION_REQUIRED",
                        "selected_candidate_id": None,
                        "selection_used_for_outcome": False,
                        "planner_traces": [],
                        "no_decision_required_reason": "no_cognitive_candidate_decision",
                        "causal_status": "UNKNOWN_PENDING_INTERVENTION",
                        "causally_decisive": None,
                    },
                    "deterministic_policy_participation": {
                        "participated": True,
                        "policy_id": "nexus-173b-evidence-quality-gate-policy",
                        "version": "NEXUS-173-B inherited unchanged",
                        "outcome": decision.get("outcome"),
                        "outcome_mapping_reason": decision.get("reason"),
                        "policy_parameters": {"structural_status": decision.get("structural_status")},
                        "selection": decision.get("selection"),
                        "evidence_need": list(decision.get("evidence_need") or []),
                    },
                    "selected_candidate": None,
                    "selected_outcome": decision.get("outcome"),
                    "commitment_changes": {
                        "changed": False, "outcome": decision.get("outcome"),
                        "prior_schema_key": None, "new_schema_key": None,
                        "current_schema_key": None, "native_commit": None,
                        "transaction_sequence": self.state.get("transaction_sequence"),
                    },
                    "remaining_uncertainty": {
                        "reason": decision.get("reason"),
                        "evidence_need": list(decision.get("evidence_need") or []),
                        "structural_status": result.get("structural_status"),
                    },
                    "reconsideration_conditions": self._generic_reconsideration_conditions(
                        decision.get("outcome"), decision.get("reason"),
                        decision.get("evidence_need"), did),
                    "provenance_references": {
                        "decision_id": did,
                        "conflict_id": None,
                        "evidence_ids": [evidence_id],
                        "supporting_evidence_ids": [],
                        "contradictory_evidence_ids": [],
                        "excluded_evidence_ids": [evidence_id],
                        "candidate_ids": [],
                        "prior_schema_key": None,
                        "current_schema_key": None,
                        "transaction_sequence": self.state.get("transaction_sequence"),
                        "pre_decision_snapshot_ref": f"snapshot:{did}",
                        "pre_decision_bundle_sha256": (
                            pre_observation_bundle.get("integrity_sha256")
                            if pre_observation_bundle else None),
                        "pre_observation_bundle_sha256": (
                            pre_observation_bundle.get("integrity_sha256")
                            if pre_observation_bundle else None),
                        "pre_commit_bundle_sha256": None,
                        "r12_journal_schema_keys": sorted(
                            str(schema_key_str(self.r12_mod, s))
                            for s in self.r12.schemas.values()),
                        "provenance_store_ref": (str(self.provenance_path)
                                                 if self.provenance_path else None),
                    },
                    "decision_basis": {
                        "summary": f"Recorded {decision.get('outcome')}: {decision.get('reason')}.",
                        "summary_references": [did],
                        "final_outcome_mechanism": "NATIVE_EVIDENCE_QUALITY_GATE_POLICY",
                        "selection_mechanism_status": "EVIDENCE_QUALITY_HOLD",
                    },
                    "provenance_categories": {
                        "available_at_decision_time": [evidence_id],
                        "examined_by_learner": [],
                        "used_by_decision_mechanism": [],
                        "causally_decisive_by_intervention": [],
                        "causal_role_unknown_or_not_established": [evidence_id],
                        "causal_status": "NOT_LABELLED_DECISIVE_WITHOUT_INTERVENTION",
                    },
                    "supporting_evidence": [],
                    "contradictory_evidence": [],
                    "decision": decision.get("outcome"),
                    "decision_basis_note": (
                        "Observation was held at the structural evidence quality "
                        "gate; no cognitive commitment update was performed."
                    ),
                    "schema_version_decision": "nexus-173c-decision-provenance/1",
                    "provenance_origin": "LIVE_NATIVE_EXECUTION",
                    "provenance_status": "RECORDED_AT_ACTUAL_OPERATION_BOUNDARIES",
                    "instrumentation": {
                        "method": "subclass observation wrapper; B policy unchanged",
                    },
                    "limitations": [
                        "Causal status unknown pending intervention; no cognitive update occurred."
                    ],
                }
                status, missing_req, missing_opt, notes = compute_justification_status(record)
                record["provenance_completeness"] = status
                record["provenance_completeness_detail"] = {
                    "missing_required": missing_req,
                    "missing_optional": missing_opt,
                    "notes": notes,
                }
                return record

        return InstrumentedRuntime


def schema_key_str(r12_mod, schema):
    return str(r12_mod.DiscoveryRuntime._schema_key(
        int(schema["length"]), schema.get("open_tokens") or {}))
