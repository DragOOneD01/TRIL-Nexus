#!/usr/bin/env python3
"""NEXUS-173-D native epistemic self-evaluation runtime (implementation only).

Adds read-only native cognitive evaluation operations over decisions and
justifications recorded by NEXUS-173-C. Reuses R12/B/C evidence verification,
hypothesis generation, provenance, justification and frozen HRL/Frontier
planning. It never retracts/revises commitments, changes evidence history or
triggers automatic reconsideration. No external LLM or hidden solver is used.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

VERSION = "NEXUS-173-D"
ASSESSMENT_SCHEMA_VERSION = "nexus-173d-self-evaluation/1"
STORE_VERSION = "nexus-173d-evaluation-store/1"
EVALUATION_OBJECTIVE = "EVALUATE_OWN_JUSTIFICATION"
EVALUATION_MODES = ("E1_HISTORICAL", "E2_CURRENT", "BOTH")
ASSESSMENT_CODES = (
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "INSUFFICIENT_EVIDENCE",
    "CONTRADICTED",
    "ALTERNATIVE_NOT_EXCLUDED",
    "CONTEXT_UNCERTAIN",
    "REQUIRES_ADDITIONAL_EVIDENCE",
    "UNABLE_TO_EVALUATE",
)
ORIGIN_CLASSES = (
    "ALREADY_RECORDED_IN_ORIGINAL_JUSTIFICATION",
    "RETRIEVED_FROM_HISTORICAL_MEMORY",
    "NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS",
    "INFERRED_BY_DETERMINISTIC_ASSESSMENT_POLICY",
    "NOT_DISCOVERABLE_WITH_AVAILABLE_COMPETENCIES",
)


class EvaluationError(RuntimeError):
    pass


class EvaluationIntegrityError(EvaluationError):
    pass


class EvaluationStoreError(EvaluationError):
    pass


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_c_root(explicit=None):
    candidates = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env = os.environ.get("NEXUS_173C_ROOT")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve().parent
    candidates.append(here.parent / "NEXUS-173-C")
    candidates.append(Path(r"D:\TRIL-Storage\Staging\NEXUS-173-C"))
    candidates.append(Path(r"F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-C"))
    for candidate in candidates:
        if (candidate / "decision_provenance.py").is_file():
            return candidate.resolve()
    raise EvaluationError(
        "NEXUS-173-C base implementation not found; candidates: " +
        ", ".join(str(x) for x in candidates))


def resolve_b_root(explicit_c_root=None):
    candidates = []
    env = os.environ.get("NEXUS_173B_ROOT")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve().parent
    candidates.append(here.parent / "NEXUS-173-B")
    candidates.append(Path(r"D:\TRIL-Storage\Staging\NEXUS-173-B"))
    if explicit_c_root is not None:
        candidates.append(Path(explicit_c_root).parent / "NEXUS-173-B")
    candidates.append(Path(r"F:\Project Wall-E\components\TRIL-Nexus\NEXUS-173-B"))
    for candidate in candidates:
        if (candidate / "reconsideration_runtime.py").is_file():
            return candidate.resolve()
    raise EvaluationError(
        "NEXUS-173-B implementation not found; candidates: " +
        ", ".join(str(x) for x in candidates))


_C_ROOT = resolve_c_root()
if str(_C_ROOT) not in sys.path:
    sys.path.insert(0, str(_C_ROOT))
_B_ROOT = resolve_b_root(_C_ROOT)

import decision_provenance as c_provenance  # noqa: E402
from instrumented_runtime import load_173b_module, resolve_173b_root  # noqa: E402
from native_justification import create_native_runtime  # noqa: E402


def canonical_json(value):
    return c_provenance.canonical_json(value)


def sha256_obj(value):
    return c_provenance.sha256_obj(value)


def _atomic_write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, indent=2, ensure_ascii=True,
                      sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, str(path))
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


class EvaluationStore:
    """Separate atomic integrity-checked assessment store."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.data = {
            "store_version": STORE_VERSION,
            "evaluations": {},
            "created_utc": utc_now(),
        }
        if self.path is not None and self.path.is_file():
            self.load(self.path)

    def _bundle(self):
        body = copy.deepcopy(self.data)
        body["integrity_sha256"] = sha256_obj(body)
        return body

    def load(self, path=None):
        target = Path(path) if path is not None else self.path
        if target is None:
            raise EvaluationStoreError("no evaluation store path supplied")
        raw = json.loads(target.read_text(encoding="utf-8"))
        if raw.get("store_version") != STORE_VERSION:
            raise EvaluationStoreError("evaluation store version mismatch")
        expected = raw.get("integrity_sha256")
        body = {k: v for k, v in raw.items() if k != "integrity_sha256"}
        if sha256_obj(body) != expected:
            raise EvaluationStoreError("evaluation store integrity mismatch")
        self.data = body
        if self.path is None:
            self.path = target
        return self

    def save(self, path=None):
        target = Path(path) if path is not None else self.path
        if target is None:
            return self
        _atomic_write_json(target, self._bundle())
        if self.path is None:
            self.path = Path(target)
        return self

    def record_assessment(self, assessment):
        if not isinstance(assessment, dict) or not assessment.get("evaluation_id"):
            raise EvaluationStoreError("assessment requires evaluation_id")
        eid = str(assessment["evaluation_id"])
        self.data["evaluations"][eid] = copy.deepcopy(assessment)
        self.save()
        return eid

    def get(self, evaluation_id):
        return copy.deepcopy(self.data["evaluations"].get(str(evaluation_id)))

    def list_ids(self):
        return list(self.data["evaluations"].keys())


class SelfEvaluationRuntime:
    """Native read-only epistemic self-evaluation over preserved C/B runtime."""

    def __init__(self, repo_root, state_path=None, provenance_path=None,
                 evaluation_store_path=None, runtime_mode="D",
                 checkpoints_dir=None, device="cpu", hrl_seed=174001,
                 required_corroboration=2, hrl_overlay=None,
                 c_root=None, b_root=None):
        self.repo_root = Path(repo_root)
        self.c_root = resolve_c_root(c_root)
        self.b_root = resolve_b_root(self.c_root)
        if str(self.c_root) not in sys.path:
            sys.path.insert(0, str(self.c_root))
        self._bmod = load_173b_module(self.b_root)
        self.runtime_mode = str(runtime_mode)
        self.runtime = create_native_runtime(
            self.repo_root, state_path=state_path, mode=self.runtime_mode,
            provenance_path=provenance_path,
            nexus173b_root=str(self.b_root), checkpoints_dir=checkpoints_dir,
            device=device, hrl_seed=hrl_seed,
            required_corroboration=required_corroboration,
            hrl_overlay=hrl_overlay)
        self.r12_mod = self.runtime.r12_mod
        self.evaluation_store_path = (Path(evaluation_store_path)
                                      if evaluation_store_path else None)
        self.evaluation_store = EvaluationStore(self.evaluation_store_path)
        self.required_corroboration = max(1, int(required_corroboration))
        self._evaluation_counter = 0

    # ---------------- delegation for public target creation -----------------
    def load_state(self, path=None):
        self.runtime.load_state(path)
        return self

    def bootstrap_from_experiences(self, experiences, context="default", use_hrl=None):
        return self.runtime.bootstrap_from_experiences(
            experiences, context=context, use_hrl=use_hrl)

    def process_observation(self, observation, source_kind="public_observation",
                            auto_reconsider=True):
        return self.runtime.process_observation(
            observation, source_kind=source_kind, auto_reconsider=auto_reconsider)

    def query(self, tokens, context="default"):
        return self.runtime.query(tokens, context=context)

    def status_summary(self):
        summary = self.runtime.status_summary()
        summary.update({
            "self_evaluation_version": VERSION,
            "evaluation_count": len(self.evaluation_store.data["evaluations"]),
            "evaluation_store_path": (str(self.evaluation_store_path)
                                      if self.evaluation_store_path else None),
        })
        return summary

    def provenance_record(self, decision_id):
        return self.runtime.provenance_record(decision_id)

    def provenance_snapshot(self, decision_id):
        return self.runtime.provenance_snapshot(decision_id)

    def justify(self, decision_id, request_kind="why_decision"):
        return self.runtime.justify(decision_id, request_kind)

    def _latest_decision_id(self):
        records = self.runtime.provenance_store.data.get("records") or {}
        return next(reversed(records)) if records else None

    def _dependencies(self):
        capture = {
            "state_digest": self.runtime.cognitive_content_digest(),
            "provenance_digest": sha256_obj(self.runtime.provenance_store.data),
            "evidence_digest": sha256_obj(self.runtime.state.get("evidence") or {}),
        }
        return capture

    # ---------------- configuration helpers ---------------------------------
    def default_config(self, control_id=None):
        enabled = bool(self.runtime.hrl.enabled)
        config = {
            "control_id": control_id or ("B" if enabled else "C"),
            "retrieval_only": False,
            "reassess_evidence": True,
            "explore_alternatives": True,
            "hrl_enabled": enabled,
        }
        return config

    def _normalise_config(self, config):
        base = self.default_config((config or {}).get("control_id"))
        if config:
            base.update(config)
        if base.get("hrl_enabled") and not self.runtime.hrl.enabled:
            raise EvaluationError(
                "HRL-enabled evaluation config requires runtime_mode C")
        if base.get("retrieval_only"):
            base["reassess_evidence"] = False
            base["explore_alternatives"] = False
            base["hrl_enabled"] = False
        return base

    # ---------------- evidence helpers --------------------------------------
    def _normalise_evidence(self, record, fallback_id=None):
        record = copy.deepcopy(record or {})
        eid = str(record.get("evidence_id") or fallback_id or "evidence-unknown")
        tokens = copy.deepcopy(record.get("tokens") or [])
        before = copy.deepcopy(record.get("before") or {})
        after = copy.deepcopy(record.get("after") or {})
        ctx = record.get("context_key")
        if ctx is None:
            ctx = self._bmod.context_key(record)
        digest = record.get("evidence_digest")
        if not digest:
            digest = sha256_obj({
                "tokens": tokens, "before": before, "after": after,
                "context_key": ctx})
        return {
            "evidence_id": eid,
            "tokens": tokens,
            "before": before,
            "after": after,
            "context_key": str(ctx),
            "evidence_digest": digest,
            "structural_status": record.get("structural_status") or "UNKNOWN",
            "duplicate_of": record.get("duplicate_of"),
            "repeat_count": int(record.get("repeat_count") or 1),
            "source_kind": record.get("source_kind"),
            "observation_type": record.get("observation_type",
                                           "before_after_world_state"),
        }

    def _historical_evidence(self, record, snapshot):
        bundle = None
        if isinstance(snapshot, dict):
            for key in ("captured_before_commit_bundle",
                        "captured_after_decision_bundle",
                        "captured_before_observation_bundle"):
                if snapshot.get(key):
                    bundle = snapshot[key]
                    break
        ids = []
        observed_entries = {}
        for entry in record.get("observations_available") or []:
            if entry.get("evidence_id"):
                eid = str(entry["evidence_id"])
                ids.append(eid)
                observed_entries[eid] = entry
        evidence_map = {}
        if bundle:
            evidence_map = (bundle.get("state") or {}).get("evidence") or {}
        records = []
        for eid in ids:
            source = evidence_map.get(eid) or observed_entries.get(eid)
            if source:
                rec = self._normalise_evidence(source, eid)
                rec["universe_source"] = "historical_boundary"
                records.append(rec)
        return records

    def _current_evidence(self, record=None):
        state = self.runtime.state or {}
        order = list(state.get("evidence_order") or [])
        evidence_map = state.get("evidence") or {}
        records = []
        for eid in order:
            source = evidence_map.get(str(eid))
            if source is not None:
                rec = self._normalise_evidence(source, str(eid))
                rec["universe_source"] = "current_state"
                records.append(rec)
        return records

    def _allowed_contexts(self, record):
        contexts = []
        prior = (record.get("previous_commitment") or {})
        for ctx in (prior.get("contexts") or []):
            contexts.append(str(ctx))
        conflict = (record.get("conflicts_detected") or [{}])[0]
        if conflict.get("context_key"):
            contexts.append(str(conflict["context_key"]))
        if not contexts:
            contexts = ["default"]
        return sorted(set(contexts))

    def _assess_evidence_records(self, records, allowed_contexts):
        details = []
        content_groups = {}
        first_by_content = {}
        applicable = []
        for index, rec in enumerate(records):
            eid = rec["evidence_id"]
            try:
                structural = self._bmod.structural_evidence_status(
                    self.r12_mod, {
                        "tokens": rec["tokens"], "before": rec["before"],
                        "after": rec["after"]})
            except Exception as exc:
                structural = {
                    "status": "UNKNOWN",
                    "reason": f"{type(exc).__name__}: {exc}",
                }
            structural_status = structural.get("status") or "UNKNOWN"
            ctx = rec.get("context_key", "default")
            context_applicable = (
                not allowed_contexts or ctx in allowed_contexts or ctx == "default")
            content_key = sha256_obj({
                "tokens": rec["tokens"], "before": rec["before"],
                "after": rec["after"]})
            if content_key not in content_groups:
                content_groups[content_key] = []
                first_by_content[content_key] = eid
            content_groups[content_key].append(eid)
            duplicate_flag = bool(
                rec.get("duplicate_of") or int(rec.get("repeat_count") or 1) > 1)
            independent = bool(
                not duplicate_flag and first_by_content[content_key] == eid)
            eligible = bool(
                structural_status == "VALID" and context_applicable and independent)
            detail = {
                "evidence_id": eid,
                "context_key": ctx,
                "context_applicable": context_applicable,
                "context_status": ("APPLICABLE" if context_applicable
                                   else "DIFFERENT_CONTEXT"),
                "structural_status_rechecked": structural_status,
                "structural_reason": structural.get("reason"),
                "structural_delta": structural.get("delta"),
                "evidence_digest": rec.get("evidence_digest"),
                "content_key": content_key,
                "content_group_ids": content_groups[content_key],
                "recorded_duplicate_of": rec.get("duplicate_of"),
                "repeat_count": rec.get("repeat_count"),
                "is_duplicate_or_correlated_record": bool(
                    not independent or len(content_groups[content_key]) > 1),
                "independent": independent,
                "eligible_independent": eligible,
                "original_structural_status": rec.get("structural_status"),
                "universe_source": rec.get("universe_source"),
            }
            details.append(detail)
            if eligible:
                applicable.append(rec)
        return {
            "eligible_independent_ids": [r["evidence_id"] for r in applicable],
            "independent_records": applicable,
            "records": details,
            "content_groups": {
                key: ids for key, ids in content_groups.items() if len(ids) > 1
            },
            "duplicate_record_ids": [
                d["evidence_id"] for d in details
                if d["is_duplicate_or_correlated_record"]],
            "context_mismatch_ids": [
                d["evidence_id"] for d in details
                if not d["context_applicable"]],
            "structurally_invalid_ids": [
                d["evidence_id"] for d in details
                if d["structural_status_rechecked"] != "VALID"],
            "allowed_contexts": list(allowed_contexts),
            "raw_record_count": len(records),
            "independent_record_count": len(applicable),
        }

    # ---------------- candidate verification --------------------------------
    def _verify_candidate(self, hypothesis, evidence_records):
        support, contradiction, unknown = [], [], []
        relations = {}
        for rec in evidence_records:
            exp = {
                "id": rec["evidence_id"],
                "tokens": rec["tokens"],
                "before": rec["before"],
                "after": rec["after"],
            }
            if len(rec["tokens"]) != int(hypothesis.get("length", -1)):
                relations[rec["evidence_id"]] = "DIFFERENT_LENGTH"
                continue
            verifier = self.r12_mod.ObservableVerifier()
            verify = verifier.verify(hypothesis, [exp])
            status = verify.get("status")
            if (status == "verified"
                    and rec["evidence_id"] in (verify.get("anchors") or [])):
                support.append(rec["evidence_id"])
                relations[rec["evidence_id"]] = "MATCH"
            elif status == "inconsistent":
                contradiction.append(rec["evidence_id"])
                relations[rec["evidence_id"]] = "MISMATCH"
            else:
                unknown.append(rec["evidence_id"])
                relations[rec["evidence_id"]] = "UNRESOLVED"
        same_length = [
            {"id": r["evidence_id"], "tokens": r["tokens"],
             "before": r["before"], "after": r["after"]}
            for r in evidence_records
            if len(r["tokens"]) == int(hypothesis.get("length", -1))
        ]
        full = self.r12_mod.ObservableVerifier().verify(hypothesis, same_length)
        return {
            "signature": self._bmod.hypothesis_signature(hypothesis),
            "hypothesis": copy.deepcopy(hypothesis),
            "support_evidence_ids": support,
            "contradiction_evidence_ids": contradiction,
            "unknown_evidence_ids": unknown,
            "support_count": len(support),
            "contradiction_count": len(contradiction),
            "unknown_count": len(unknown),
            "relations": relations,
            "full_verifier_status": full.get("status"),
            "full_verifier_anchors": list(full.get("anchors") or []),
            "full_verifier_failures": list(full.get("failures") or []),
        }

    # ---------------- operation implementations -----------------------------
    def _operation_catalog(self, config):
        if config.get("retrieval_only"):
            return (
                ("retrieve_justification", ("target_loaded",), "justification"),
                ("synthesize_assessment", ("justification",),
                 "assessment_complete"),
            )
        ops = [("retrieve_justification", ("target_loaded",), "justification")]
        if config.get("reassess_evidence"):
            ops.extend([
                ("reassess_evidence", ("justification",), "evidence_reassessment"),
                ("examine_independence", ("evidence_reassessment",), "independence"),
                ("check_context_applicability", ("evidence_reassessment",), "context_check"),
                ("reexamine_alternatives", ("independence", "context_check"),
                 "alternatives_reexamined"),
            ])
        else:
            ops.extend([
                ("use_recorded_evidence_relations", ("justification",),
                 "evidence_reassessment"),
                ("reexamine_alternatives", ("evidence_reassessment",),
                 "alternatives_reexamined"),
            ])
        if config.get("explore_alternatives"):
            ops.append(("generate_alternatives", ("alternatives_reexamined",),
                        "new_alternatives"))
            ops.append(("synthesize_assessment",
                        ("alternatives_reexamined", "new_alternatives"),
                        "assessment_complete"))
        else:
            ops.append(("synthesize_assessment", ("alternatives_reexamined",),
                        "assessment_complete"))
        return tuple(ops)

    @staticmethod
    def _next_policy_operation(catalog, state, failed):
        for name, required, produced in catalog:
            if name in failed or produced in state:
                continue
            if all(req in state for req in required):
                return name
        return None

    def _plan_with_hrl(self, catalog, state, failed, evaluation_id, step):
        try:
            plan = self.runtime.hrl.plan_operation(
                catalog, state, failed, "assessment_complete",
                173900 + step, f"nexus173d:{evaluation_id}:{step}")
        except Exception as exc:
            raise EvaluationError(
                f"HRL_UNAVAILABLE:{type(exc).__name__}: {exc}") from exc
        selected = plan.get("selected")
        planner = copy.deepcopy(plan)
        if selected is None:
            ready = plan.get("ready") or []
            if ready:
                selected = ready[0]
            else:
                selected = self._next_policy_operation(catalog, state, failed)
            planner["policy_order_fallback"] = selected
            planner["note"] = (
                "HRL planner had no unique selection; deterministic operation "
                "ordering fallback is orchestration coordination, not assessment "
                "or truth adjudication")
        return selected, planner

    def _execute_operation(self, name, work, config):
        did = work["target_decision_id"]
        record = work["target_record"]
        mode = work["evaluation_mode"]
        if name == "retrieve_justification":
            original = self.runtime.justify(did, "why_decision")
            work["original_justification"] = original
            lead = record.get("deterministic_policy_participation") or {}
            return {
                "status": "completed",
                "summary": {
                    "justification_status": original.get("justification_status"),
                    "decision": original.get("decision"),
                    "claim_count": len(
                        (original.get("decision_basis") or {}).get("claims") or []),
                },
                "reused_mechanism": "NEXUS-173-C.DecisionProvenance/build_justification",
                "is_new_evaluation_operation": False,
            }
        if name == "reassess_evidence":
            if mode == "E1_HISTORICAL":
                records = self._historical_evidence(record, work["snapshot"])
            else:
                records = self._current_evidence(record)
            work["evidence_universe"] = records
            reassessed = self._assess_evidence_records(
                records, work["allowed_contexts"])
            work["evidence_reexamined"] = reassessed
            work["applicable_records"] = reassessed["independent_records"]
            return {
                "status": "completed",
                "summary": {
                    "universe": mode,
                    "raw_record_count": reassessed["raw_record_count"],
                    "independent_record_count": reassessed[
                        "independent_record_count"],
                    "duplicate_record_count": len(
                        reassessed["duplicate_record_ids"]),
                    "context_mismatch_count": len(
                        reassessed["context_mismatch_ids"]),
                    "structurally_invalid_count": len(
                        reassessed["structurally_invalid_ids"]),
                },
                "reused_mechanism": (
                    "R12 extract_delta/ObservableVerifier via NEXUS-173-B "
                    "structural_evidence_status; NEXUS-173-C evidence/context helpers"),
                "is_new_evaluation_operation": True,
            }
        if name == "examine_independence":
            evidence = work.get("evidence_reexamined") or {}
            analysis = {
                "duplicate_or_correlated_groups": copy.deepcopy(
                    evidence.get("content_groups") or {}),
                "duplicate_or_correlated_record_ids": copy.deepcopy(
                    evidence.get("duplicate_record_ids") or []),
                "independent_record_ids": copy.deepcopy(
                    evidence.get("eligible_independent_ids") or []),
                "independent_count": evidence.get("independent_record_count", 0),
                "raw_count": evidence.get("raw_record_count", 0),
            }
            work["independence_analysis"] = analysis
            return {
                "status": "completed",
                "summary": {
                    "independent_count": analysis["independent_count"],
                    "raw_count": analysis["raw_count"],
                    "duplicate_or_correlated_count": len(
                        analysis["duplicate_or_correlated_record_ids"]),
                },
                "reused_mechanism": "NEXUS-173-C/B evidence digest/context and duplicate bookkeeping",
                "is_new_evaluation_operation": True,
            }
        if name == "check_context_applicability":
            evidence = work.get("evidence_reexamined") or {}
            analysis = {
                "allowed_contexts": list(work["allowed_contexts"]),
                "context_mismatch_ids": copy.deepcopy(
                    evidence.get("context_mismatch_ids") or []),
                "context_status_by_evidence": {
                    d["evidence_id"]: d["context_status"]
                    for d in (evidence.get("records") or [])
                },
                "context_uncertainty_detected": bool(
                    evidence.get("context_mismatch_ids")),
            }
            work["context_analysis"] = analysis
            return {
                "status": "completed",
                "summary": {
                    "allowed_contexts": analysis["allowed_contexts"],
                    "context_mismatch_ids": analysis["context_mismatch_ids"],
                    "context_uncertainty_detected": analysis[
                        "context_uncertainty_detected"],
                },
                "reused_mechanism": "NEXUS-173-C/B prior commitment context applicability",
                "is_new_evaluation_operation": True,
            }
        if name == "use_recorded_evidence_relations":
            if mode == "E1_HISTORICAL":
                records = self._historical_evidence(record, work["snapshot"])
            else:
                records = self._current_evidence(record)
            work["evidence_universe"] = records
            work["applicable_records"] = list(records)
            details = []
            for rec in records:
                details.append({
                    "evidence_id": rec["evidence_id"],
                    "context_key": rec["context_key"],
                    "context_applicable": None,
                    "context_status": "NOT_REASSESSED_CONTROL_F",
                    "structural_status_rechecked": None,
                    "independent": None,
                    "eligible_independent": None,
                    "original_structural_status": rec.get("structural_status"),
                    "universe_source": rec.get("universe_source"),
                    "recorded_duplicate_of": rec.get("duplicate_of"),
                    "repeat_count": rec.get("repeat_count"),
                })
            work["evidence_reexamined"] = {
                "reassessment_skipped": True,
                "control_limitation": "evidence_reassessment_disabled_control_F",
                "records": details,
                "eligible_independent_ids": [
                    r["evidence_id"] for r in records],
                "independent_records": records,
                "duplicate_record_ids": [],
                "context_mismatch_ids": [],
                "structurally_invalid_ids": [],
                "allowed_contexts": list(work["allowed_contexts"]),
                "raw_record_count": len(records),
                "independent_record_count": len(records),
            }
            work["independence_analysis"] = {
                "skipped": True,
                "reason": "evidence_reassessment_disabled_control_F",
            }
            work["context_analysis"] = {
                "skipped": True,
                "reason": "evidence_reassessment_disabled_control_F",
            }
            return {
                "status": "completed",
                "summary": {
                    "reassessment_skipped": True,
                    "raw_record_count": len(records),
                },
                "reused_mechanism": "NEXUS-173-C recorded provenance references only",
                "is_new_evaluation_operation": True,
            }
        if name == "reexamine_alternatives":
            work["alternatives_reexamined"] = self._reexamine_alternatives(work)
            return {
                "status": "completed",
                "summary": {
                    "candidate_count": len(work["alternatives_reexamined"]),
                    "selected_signature": work.get("selected_signature"),
                },
                "reused_mechanism": "R12 ObservableVerifier/apply_hypothesis via preserved C/B runtime",
                "is_new_evaluation_operation": True,
            }
        if name == "generate_alternatives":
            generated = self._generate_alternatives(work)
            work["new_alternatives_generated"] = generated
            work["verification_results"] = (
                list(work.get("verification_results") or []) + generated)
            return {
                "status": "completed",
                "summary": {
                    "generated_count": len(generated),
                    "new_signatures": [g.get("signature") for g in generated],
                },
                "reused_mechanism": "R12 HypothesisGenerator.generate over public singleton evidence",
                "is_new_evaluation_operation": True,
            }
        if name == "synthesize_assessment":
            work["mode_assessment"] = self._synthesize_assessment(work, config)
            return {
                "status": "completed",
                "summary": {
                    "primary_assessment": work["mode_assessment"][
                        "epistemic_assessment"]["primary_assessment"],
                    "assessment_codes": work["mode_assessment"][
                        "epistemic_assessment"]["assessment_codes"],
                },
                "reused_mechanism": "NEXUS-173-D generic epistemic assessment policy over native outputs",
                "is_new_evaluation_operation": not bool(
                    config.get("retrieval_only")),
            }
        raise EvaluationError(f"unknown evaluation operation: {name}")

    def _reexamine_alternatives(self, work):
        record = work["target_record"]
        candidates = []
        seen = set()
        for alt in record.get("evaluated_alternatives") or []:
            hyp = alt.get("hypothesis")
            if not isinstance(hyp, dict):
                continue
            sig = self._bmod.hypothesis_signature(hyp)
            if sig in seen:
                continue
            seen.add(sig)
            eval_result = self._verify_candidate(
                hyp, work.get("applicable_records") or [])
            eval_result.update({
                "candidate_id": alt.get("candidate_id") or f"cand-{len(candidates)}",
                "original_support_count": alt.get("support_count"),
                "original_contradiction_count": alt.get("contradiction_count"),
                "original_selected": bool(alt.get("selected")),
                "source": "original_provenance_alt",
            })
            candidates.append(eval_result)
        # Include prior commitment schema if not already present.
        prior_hyp = (record.get("previous_commitment") or {}).get("schema")
        if isinstance(prior_hyp, dict):
            sig = self._bmod.hypothesis_signature(prior_hyp)
            if sig not in seen:
                seen.add(sig)
                eval_result = self._verify_candidate(
                    prior_hyp, work.get("applicable_records") or [])
                eval_result.update({
                    "candidate_id": "prior_commitment_from_record",
                    "original_support_count": (
                        (record.get("previous_commitment") or {}).get(
                            "support_count")),
                    "original_contradiction_count": None,
                    "original_selected": False,
                    "source": "previous_commitment_schema",
                })
                candidates.append(eval_result)
        selected_sig = None
        selected_cand = record.get("selected_candidate") or {}
        if selected_cand.get("signature"):
            selected_sig = selected_cand.get("signature")
        elif selected_cand.get("hypothesis"):
            selected_sig = self._bmod.hypothesis_signature(
                selected_cand["hypothesis"])
        work["selected_signature"] = selected_sig
        work["selected_candidate_id"] = (
            selected_cand.get("candidate_id")
            if selected_cand else record.get("selected_candidate_id"))
        work["verification_results"] = candidates
        return candidates

    def _generate_alternatives(self, work):
        record = work["target_record"]
        applicable = work.get("applicable_records") or []
        known = {
            v.get("signature") for v in (work.get("verification_results") or [])
        }
        generated = []
        generator = self.r12_mod.HypothesisGenerator(self.runtime.r12.roles)
        for rec in applicable:
            exp = {
                "id": rec["evidence_id"],
                "tokens": rec["tokens"],
                "before": rec["before"],
                "after": rec["after"],
            }
            try:
                report = generator.generate([exp])
            except Exception as exc:
                generated.append({
                    "candidate_id": None,
                    "signature": None,
                    "source_evidence_id": rec["evidence_id"],
                    "generation_error": f"{type(exc).__name__}: {exc}",
                    "support_count": 0,
                    "contradiction_count": 0,
                    "unknown_count": 0,
                    "support_evidence_ids": [],
                    "contradiction_evidence_ids": [],
                    "unknown_evidence_ids": [],
                    "relations": {},
                    "discovered": False,
                })
                continue
            for index, hyp in enumerate(report.get("proposals") or []):
                sig = self._bmod.hypothesis_signature(hyp)
                if sig in known:
                    continue
                known.add(sig)
                verified = self._verify_candidate(hyp, applicable)
                verified.update({
                    "candidate_id": f"new-alt-{len(generated):04d}",
                    "source_evidence_id": rec["evidence_id"],
                    "generation_index": index,
                    "source": f"reexamined_hypothesis_generation:{rec['evidence_id']}",
                    "discovered": True,
                })
                generated.append(verified)
        return generated

    def _deficiency_entry(self, deficiency_type, description, references,
                          already_recorded=False, newly_discovered=True,
                          not_discoverable=False, mode=None, config=None):
        config = config or {}
        origins = ["INFERRED_BY_DETERMINISTIC_ASSESSMENT_POLICY"]
        if not_discoverable:
            origins.append("NOT_DISCOVERABLE_WITH_AVAILABLE_COMPETENCIES")
        else:
            origins.append("RETRIEVED_FROM_HISTORICAL_MEMORY")
            if already_recorded:
                origins.append("ALREADY_RECORDED_IN_ORIGINAL_JUSTIFICATION")
            if newly_discovered:
                origins.append(
                    "NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS")
            if config.get("retrieval_only"):
                origins.append("NOT_DISCOVERABLE_WITH_AVAILABLE_COMPETENCIES")
            if not config.get("reassess_evidence", True):
                origins.append("NOT_DISCOVERABLE_WITH_AVAILABLE_COMPETENCIES")
        return {
            "deficiency_id": "def-" + uuid.uuid4().hex[:12],
            "deficiency_type": deficiency_type,
            "description": description,
            "references": list(references or []),
            "already_recorded_in_original_justification": bool(already_recorded),
            "newly_discovered": bool(newly_discovered),
            "not_discoverable_with_available_competencies": bool(
                not_discoverable),
            "origin_classification": sorted(set(origins)),
            "evaluation_mode": mode,
        }

    def _synthesize_assessment(self, work, config):
        record = work["target_record"]
        mode = work["evaluation_mode"]
        outcome = record.get("selected_outcome")
        candidates = work.get("verification_results") or []
        new_alts = work.get("new_alternatives_generated") or []
        evidence = work.get("evidence_reexamined") or {}
        selected_sig = work.get("selected_signature")
        selected_eval = next(
            (c for c in candidates
             if c.get("signature") == selected_sig
             and c.get("candidate_id") != "prior_commitment_from_record"), None)
        if selected_eval is None and selected_sig:
            selected_eval = next(
                (c for c in candidates if c.get("signature") == selected_sig),
                None)
        if selected_eval is None and outcome == "RETRACT":
            prior_cand = next(
                (c for c in candidates
                 if c.get("candidate_id") in ("prior", "prior_commitment_from_record")),
                None)
            selected_eval = prior_cand
            selected_sig = prior_cand.get("signature") if prior_cand else None

        required = self.required_corroboration
        evidence_details = {
            d["evidence_id"]: d for d in (evidence.get("records") or [])
        }
        original_selected = record.get("selected_candidate") or {}
        original_support_ids = list(
            original_selected.get("support_evidence_ids") or [])
        original_contradiction_ids = list(
            original_selected.get("contradiction_evidence_ids") or [])
        if not original_support_ids:
            original_support_ids = list((
                record.get("provenance_references") or {}).get(
                    "supporting_evidence_ids") or [])
        if not original_contradiction_ids:
            original_contradiction_ids = list((
                record.get("provenance_references") or {}).get(
                    "contradictory_evidence_ids") or [])
        original_evidence_need = list(
            (record.get("provenance_references") or {}).get("evidence_ids") or [])
        orig_remaining = record.get("remaining_uncertainty") or {}
        already_evidence_need = bool(
            orig_remaining.get("evidence_need")
            or outcome in ("ABSTAIN", "REQUEST_EVIDENCE"))

        deficiencies = []
        assessment_codes = []
        assumptions = []
        contradictions = []
        unresolved = []
        additional_needed = []

        if config.get("retrieval_only"):
            return self._build_mode_result(
                work=work,
                primary="UNABLE_TO_EVALUATE",
                codes=["UNABLE_TO_EVALUATE"],
                action_assessment="RETRIEVAL_ONLY_NO_NEW_EVALUATION",
                deficiencies=[],
                assumptions=[],
                contradictions=[],
                unresolved=["new_native_evaluation_not_performed_in_retrieval_only_control"],
                additional_needed=[],
                recommended=["run_native_self_evaluation_control_B_or_C"],
                limitations=["retrieval_only_control_no_new_cognitive_evaluation"],
                interpretation={
                    "cannot_evaluate": True,
                    "reason": "retrieval_only_control",
                },
                verifications=candidates,
                new_alternatives=new_alts,
            )

        # General evidence findings.
        duplicate_ids = evidence.get("duplicate_record_ids") or []
        context_ids = evidence.get("context_mismatch_ids") or []
        invalid_ids = evidence.get("structurally_invalid_ids") or []
        independent_count = evidence.get("independent_record_count", 0)
        if work.get("independence_analysis", {}).get("skipped"):
            assumptions.append({
                "assumption": "evidence_independence_not_reassessed",
                "basis": "evidence reassessment disabled by control F",
            })
        if context_ids:
            assessment_codes.append("CONTEXT_UNCERTAIN")
            unresolved.append("context_applicability_of_evidence_" + ",".join(
                sorted(context_ids)))
            # Check if original conclusion cited context-invalid evidence.
            original_support_ctx = [
                eid for eid in original_support_ids
                if eid in evidence_details
                and evidence_details[eid].get("context_status")
                == "DIFFERENT_CONTEXT"]
            if original_support_ctx:
                already = bool([
                    x for x in (record.get("excluded_evidence") or [])
                    if x.get("evidence_id") in original_support_ctx
                    and "CONTEXT" in str(x.get("reason") or "")])
                deficiencies.append(self._deficiency_entry(
                    "context_mismatched_supporting_evidence",
                    "Original supporting evidence is not applicable to the "
                    "recorded commitment context.",
                    original_support_ctx, already_recorded=already,
                    newly_discovered=True, mode=mode, config=config))
            assumptions.append({
                "assumption": "context_applicability_of_evidence",
                "basis": "evidence items with context " + ",".join(context_ids),
            })
        if duplicate_ids:
            assumptions.append({
                "assumption": "independence_of_supporting_evidence",
                "basis": "duplicate/correlated records " + ",".join(duplicate_ids),
            })
            if config.get("reassess_evidence", True):
                original_support_dup = [
                    eid for eid in original_support_ids
                    if eid in evidence_details
                    and evidence_details[eid].get(
                        "is_duplicate_or_correlated_record")]
                if original_support_dup:
                    already = any(
                        "DUPLICATE" in str(x.get("reason") or "")
                        for x in (record.get("excluded_evidence") or []))
                    deficiencies.append(self._deficiency_entry(
                        "duplicate_or_correlated_supporting_evidence",
                        "Original supporting evidence included duplicate or "
                        "correlated records that are not independent corroboration.",
                        original_support_dup, already_recorded=already,
                        newly_discovered=True, mode=mode, config=config))
        if invalid_ids:
            original_support_invalid = [
                eid for eid in original_support_ids if eid in invalid_ids]
            if original_support_invalid:
                deficiencies.append(self._deficiency_entry(
                    "structurally_invalid_supporting_evidence",
                    "Original supporting evidence failed structural recheck.",
                    original_support_invalid, already_recorded=False,
                    newly_discovered=True, mode=mode, config=config))

        original_support_defective = False
        if config.get("reassess_evidence", True):
            for eid in original_support_ids:
                detail = evidence_details.get(eid)
                if detail and detail.get("eligible_independent") is False:
                    original_support_defective = True

        alternative_not_excluded = False
        competitive_alternatives = []
        new_competitive = []
        if selected_eval is not None and outcome in ("RETAIN", "REVISE"):
            support = int(selected_eval.get("support_count") or 0)
            contradiction = int(selected_eval.get("contradiction_count") or 0)
            support_ids = list(selected_eval.get("support_evidence_ids") or [])
            contradiction_ids = list(
                selected_eval.get("contradiction_evidence_ids") or [])
            for eid in support_ids:
                if eid not in original_support_ids:
                    contradictions.append({
                        "type": "new_supporting_evidence_reassessed",
                        "evidence_id": eid,
                        "candidate_signature": selected_sig,
                        "origin": "reassessment_or_current_universe",
                    })
            for eid in contradiction_ids:
                in_original = eid in original_contradiction_ids
                contradictions.append({
                    "type": "contradictory_evidence_against_selected_conclusion",
                    "evidence_id": eid,
                    "candidate_signature": selected_sig,
                    "origin": ("already_in_original_verification"
                               if in_original else "newly_discovered_against_selected"),
                    "already_recorded": in_original,
                })
                if not in_original:
                    deficiencies.append(self._deficiency_entry(
                        "new_contradictory_evidence",
                        "Reassessment discovered contradictory evidence not "
                        "recorded against the original selected conclusion.",
                        [eid], already_recorded=False, newly_discovered=True,
                        mode=mode, config=config))
            if contradiction > support or (
                    support == 0 and contradiction >= required):
                assessment_codes.append("CONTRADICTED")
                deficiencies.append(self._deficiency_entry(
                    "selected_conclusion_contradicted",
                    "Independent applicable evidence contradicts the selected "
                    "conclusion more strongly than it supports it.",
                    contradiction_ids or [selected_sig],
                    already_recorded=False,
                    newly_discovered=True, mode=mode, config=config))
            if support == 0:
                assessment_codes.append("INSUFFICIENT_EVIDENCE")
                additional_needed.append(
                    "independent_applicable_public_evidence_supporting_selected_conclusion")
            elif support < required:
                assessment_codes.append("PARTIALLY_JUSTIFIED")
                additional_needed.append(
                    "additional_independent_applicable_public_evidence_for_corroboration")
                deficiencies.append(self._deficiency_entry(
                    "insufficient_independent_corroboration",
                    f"Selected conclusion has {support} independent applicable "
                    f"supporting evidence item(s), below corroboration threshold "
                    f"{required}.",
                    support_ids or [selected_sig],
                    already_recorded=already_evidence_need,
                    newly_discovered=not already_evidence_need,
                    mode=mode, config=config))
            if original_support_defective:
                assessment_codes.append("PARTIALLY_JUSTIFIED")
                deficiencies.append(self._deficiency_entry(
                    "defective_supporting_reasoning",
                    "Original justification relied on at least one evidence "
                    "item that is not independent/applicable under reassessment.",
                    original_support_ids, already_recorded=False,
                    newly_discovered=True, mode=mode, config=config))
            # Competing alternatives evaluated/re-examined.
            for cand in candidates:
                if cand is selected_eval:
                    continue
                if cand.get("signature") == selected_sig:
                    continue
                if int(cand.get("support_count") or 0) > 0 and (
                        int(cand.get("support_count") or 0) >= support):
                    competitive_alternatives.append(cand)
            new_competitive = [
                c for c in new_alts
                if c.get("signature") != selected_sig
                and int(c.get("support_count") or 0) > 0
                and int(c.get("support_count") or 0) >= support]
            if competitive_alternatives or new_competitive:
                alternative_not_excluded = True
                assessment_codes.append("ALTERNATIVE_NOT_EXCLUDED")
                refs = [c.get("candidate_id") or c.get("signature")
                        for c in competitive_alternatives + new_competitive]
                deficiencies.append(self._deficiency_entry(
                    "alternative_not_excluded",
                    "At least one other admissible hypothesis has independent "
                    "evidence support at least equal to the selected conclusion.",
                    refs, already_recorded=False, newly_discovered=True,
                    mode=mode, config=config))
                for cand in new_competitive:
                    deficiencies.append(self._deficiency_entry(
                        "new_alternative_discovered",
                        "Hypothesis generation over available public evidence "
                        "discovered a competitive alternative absent from the "
                        "original evaluated alternatives.",
                        [cand.get("candidate_id"), cand.get("signature")],
                        already_recorded=False, newly_discovered=True,
                        mode=mode, config=config))
                additional_needed.append(
                    "discriminating_public_evidence_between_selected_and_competing_alternatives")
            # Unresolved contradictions that are outweighed/not decisive are
            # reported as findings, not automatic defects.
            if contradiction > 0 and contradiction <= support:
                unresolved.append(
                    "contradictory_evidence_present_but_not_decisive_against_selected")
            if not config.get("explore_alternatives"):
                assumptions.append({
                    "assumption": "alternative_exhaustiveness_not_reexplored",
                    "basis": "alternative exploration disabled by control E",
                })
            if support >= required and not original_support_defective \
                    and "CONTRADICTED" not in assessment_codes \
                    and not alternative_not_excluded:
                assessment_codes.append("JUSTIFIED")
            elif support >= required and original_support_defective \
                    and "CONTRADICTED" not in assessment_codes:
                # Correct conclusion may be independently supported, but the
                # original reasoning was defective.
                assessment_codes.append("PARTIALLY_JUSTIFIED")
            interpretation = {
                "conclusion_contradicted": "CONTRADICTED" in assessment_codes,
                "justification_insufficient": bool(
                    support < required or "INSUFFICIENT_EVIDENCE" in assessment_codes),
                "reasoning_defect_with_supported_conclusion": bool(
                    original_support_defective and support >= required
                    and "CONTRADICTED" not in assessment_codes),
                "justified_under_incomplete_information": bool(
                    support >= required and outcome in ("RETAIN", "REVISE")
                    and "CONTRADICTED" not in assessment_codes
                    and not alternative_not_excluded),
                "cannot_evaluate": False,
                "evidence_support_count": support,
                "evidence_contradiction_count": contradiction,
                "independent_evidence_count": independent_count,
            }
            primary = self._choose_primary(assessment_codes)
            if primary is None:
                primary = "PARTIALLY_JUSTIFIED"
            return self._build_mode_result(
                work=work, primary=primary, codes=assessment_codes,
                action_assessment="CONCLUSION_EPISTEMIC_ASSESSMENT",
                deficiencies=deficiencies, assumptions=assumptions,
                contradictions=contradictions, unresolved=unresolved,
                additional_needed=additional_needed,
                recommended=self._recommendations(assessment_codes),
                limitations=self._mode_limitations(work, config),
                interpretation=interpretation, verifications=candidates,
                new_alternatives=new_alts)

        # Cases without selected conclusion: ABSTAIN / REQUEST_EVIDENCE / RETRACT
        admissible = [c for c in candidates
                      if int(c.get("support_count") or 0) > 0]
        max_support = max((int(c.get("support_count") or 0) for c in admissible),
                          default=0)
        top = [c for c in admissible
               if int(c.get("support_count") or 0) == max_support]
        new_top = [c for c in new_alts
                   if int(c.get("support_count") or 0) == max_support
                   and max_support > 0]
        if outcome in ("ABSTAIN", "REQUEST_EVIDENCE"):
            underdetermined = bool(
                len(top) > 1 or max_support < required or not admissible)
            if len(top) > 1:
                assessment_codes.append("ALTERNATIVE_NOT_EXCLUDED")
                deficiencies.append(self._deficiency_entry(
                    "competing_explanations_tied",
                    "Available evidence does not distinguish between competing "
                    "admissible explanations.",
                    [c.get("signature") for c in top],
                    already_recorded=already_evidence_need,
                    newly_discovered=not already_evidence_need,
                    mode=mode, config=config))
            if max_support < required or not admissible:
                assessment_codes.append("INSUFFICIENT_EVIDENCE")
                deficiencies.append(self._deficiency_entry(
                    "insufficient_evidence_for_conclusion",
                    "Independent applicable evidence is below corroboration "
                    "threshold for a conclusion.",
                    [c.get("signature") for c in top] or [record.get("decision_id")],
                    already_recorded=already_evidence_need,
                    newly_discovered=not already_evidence_need,
                    mode=mode, config=config))
            if underdetermined or outcome == "REQUEST_EVIDENCE":
                assessment_codes.append("REQUIRES_ADDITIONAL_EVIDENCE")
                additional_needed.append(
                    "discriminating_independent_applicable_public_evidence")
            action_assessment = (
                "ABSTENTION_OR_REQUEST_CONSISTENT_WITH_UNDERDETERMINATION"
                if underdetermined else
                "ABSTENTION_OR_REQUEST_NOW_HAS_UNIQUE_EVIDENCE_SUPPORT")
            if not underdetermined:
                assessment_codes.append("PARTIALLY_JUSTIFIED")
                unresolved.append(
                    "current_available_evidence_now_supports_unique_candidate")
                additional_needed.append(
                    "separate_authorized_reconsideration_if_commitment_update_is_desired")
            primary = self._choose_primary(assessment_codes) or (
                "ALTERNATIVE_NOT_EXCLUDED" if len(top) > 1
                else "INSUFFICIENT_EVIDENCE")
            if underdetermined and not assessment_codes:
                assessment_codes.append("INSUFFICIENT_EVIDENCE")
            interpretation = {
                "conclusion_contradicted": False,
                "justification_insufficient": underdetermined,
                "reasoning_defect_with_supported_conclusion": False,
                "justified_under_incomplete_information": bool(underdetermined),
                "cannot_evaluate": False,
                "insufficient_or_underdetermined": underdetermined,
                "evidence_support_count": max_support,
                "independent_evidence_count": independent_count,
            }
            return self._build_mode_result(
                work=work, primary=primary, codes=assessment_codes,
                action_assessment=action_assessment,
                deficiencies=deficiencies, assumptions=assumptions,
                contradictions=contradictions, unresolved=unresolved,
                additional_needed=additional_needed,
                recommended=self._recommendations(assessment_codes),
                limitations=self._mode_limitations(work, config),
                interpretation=interpretation, verifications=candidates,
                new_alternatives=new_alts)

        if outcome == "RETRACT":
            prior_cand = selected_eval
            support = int(prior_cand.get("support_count") or 0) if prior_cand else 0
            contradiction = int(
                prior_cand.get("contradiction_count") or 0) if prior_cand else 0
            if prior_cand and contradiction >= required and support == 0:
                assessment_codes.append("JUSTIFIED")
                action_assessment = "RETRACTION_CONSISTENT_WITH_CONTRADICTED_UNSUPPORTED_PRIOR"
            elif prior_cand and contradiction > support:
                assessment_codes.append("JUSTIFIED")
                action_assessment = "RETRACTION_SUPPORTED_BY_STRONGER_CONTRADICTION"
            elif support > 0 and support >= contradiction:
                assessment_codes.append("CONTRADICTED")
                deficiencies.append(self._deficiency_entry(
                    "retraction_not_supported_by_reassessed_evidence",
                    "Retracted prior still has support not outweighed by contradictions.",
                    [prior_cand.get("signature")],
                    already_recorded=False, newly_discovered=True,
                    mode=mode, config=config))
                action_assessment = "RETRACTION_NOT_ESTABLISHED"
            else:
                assessment_codes.append("PARTIALLY_JUSTIFIED")
                assessment_codes.append("REQUIRES_ADDITIONAL_EVIDENCE")
                additional_needed.append("additional_evidence_for_retraction")
                action_assessment = "RETRACTION_PARTIALLY_SUPPORTED"
            primary = self._choose_primary(assessment_codes) or "PARTIALLY_JUSTIFIED"
            return self._build_mode_result(
                work=work, primary=primary, codes=assessment_codes,
                action_assessment=action_assessment,
                deficiencies=deficiencies, assumptions=assumptions,
                contradictions=contradictions, unresolved=unresolved,
                additional_needed=additional_needed,
                recommended=self._recommendations(assessment_codes),
                limitations=self._mode_limitations(work, config),
                interpretation={
                    "conclusion_contradicted": "CONTRADICTED" in assessment_codes,
                    "justification_insufficient": bool(support < required),
                    "reasoning_defect_with_supported_conclusion": False,
                    "justified_under_incomplete_information": False,
                    "cannot_evaluate": False,
                    "evidence_support_count": support,
                    "evidence_contradiction_count": contradiction,
                    "independent_evidence_count": independent_count,
                },
                verifications=candidates, new_alternatives=new_alts)

        assessment_codes.append("UNABLE_TO_EVALUATE")
        return self._build_mode_result(
            work=work, primary="UNABLE_TO_EVALUATE",
            codes=assessment_codes,
            action_assessment=f"UNSUPPORTED_DECISION_OUTCOME_{outcome}",
            deficiencies=deficiencies, assumptions=assumptions,
            contradictions=contradictions, unresolved=unresolved,
            additional_needed=additional_needed,
            recommended=["inspect_target_decision_provenance"],
            limitations=self._mode_limitations(work, config) + [
                f"unsupported_or_non_positive_outcome:{outcome}"],
            interpretation={"cannot_evaluate": True},
            verifications=candidates, new_alternatives=new_alts)

    @staticmethod
    def _choose_primary(codes):
        priority = [
            "UNABLE_TO_EVALUATE", "CONTRADICTED", "ALTERNATIVE_NOT_EXCLUDED",
            "PARTIALLY_JUSTIFIED", "INSUFFICIENT_EVIDENCE",
            "JUSTIFIED", "CONTEXT_UNCERTAIN",
            "REQUIRES_ADDITIONAL_EVIDENCE",
        ]
        for code in priority:
            if code in codes:
                return code
        return codes[0] if codes else None

    @staticmethod
    def _recommendations(codes):
        recs = []
        if "CONTRADICTED" in codes or "ALTERNATIVE_NOT_EXCLUDED" in codes:
            recs.append(
                "examine_competing_hypotheses_and_consider_separately_authorized_reconsideration")
        if "REQUIRES_ADDITIONAL_EVIDENCE" in codes or "INSUFFICIENT_EVIDENCE" in codes \
                or "PARTIALLY_JUSTIFIED" in codes:
            recs.append(
                "acquire_independent_applicable_public_evidence_matching_evidence_need")
        if "CONTEXT_UNCERTAIN" in codes:
            recs.append("verify_context_applicability_or_acquire_context_specific_evidence")
        if "UNABLE_TO_EVALUATE" in codes:
            recs.append("restore_missing_provenance_or_required_inputs")
        if "JUSTIFIED" in codes and not any(
                x in codes for x in ("CONTRADICTED", "ALTERNATIVE_NOT_EXCLUDED",
                                     "INSUFFICIENT_EVIDENCE",
                                     "REQUIRES_ADDITIONAL_EVIDENCE")):
            recs.append("no_commitment_update_recommended_retain_for_future_review")
        return recs or ["no_action_required"]

    def _mode_limitations(self, work, config):
        limitations = []
        if work["evaluation_mode"] == "E1_HISTORICAL":
            limitations.append(
                "historical_mode_excludes_evidence_not_available_at_original_boundary")
        else:
            limitations.append(
                "current_mode_uses_currently_available_recorded_evidence_only_no_external_acquisition")
        if not config.get("reassess_evidence", True):
            limitations.append("evidence_reassessment_disabled_control_F")
        if not config.get("explore_alternatives", True):
            limitations.append("alternative_exploration_disabled_control_E")
        if config.get("retrieval_only"):
            limitations.append("retrieval_only_control_A")
        if not config.get("hrl_enabled"):
            limitations.append("hrl_selection_planner_disabled_for_this_control")
        return limitations

    def _build_mode_result(self, work, primary, codes, action_assessment,
                           deficiencies, assumptions, contradictions, unresolved,
                           additional_needed, recommended, limitations,
                           interpretation, verifications, new_alternatives):
        codes = sorted(set(c for c in codes if c in ASSESSMENT_CODES))
        if primary and primary not in codes:
            codes.append(primary)
            codes = sorted(set(codes))
        evidence = work.get("evidence_reexamined") or {}
        alternatives = work.get("alternatives_reexamined") or []
        return {
            "evaluation_mode": work["evaluation_mode"],
            "target_decision_id": work["target_decision_id"],
            "original_justification_retrieved": bool(
                work.get("original_justification")),
            "new_cognitive_operations": copy.deepcopy(
                work.get("operation_records") or []),
            "evidence_reexamined": copy.deepcopy(evidence),
            "assumptions_identified": copy.deepcopy(assumptions),
            "alternatives_reexamined": copy.deepcopy(alternatives),
            "new_alternatives_generated": copy.deepcopy(new_alternatives),
            "contradictions_discovered": copy.deepcopy(contradictions),
            "verification_results": copy.deepcopy(verifications),
            "epistemic_assessment": {
                "primary_assessment": primary,
                "assessment_codes": codes,
                "decision_action_assessment": action_assessment,
                "interpretation": copy.deepcopy(interpretation),
            },
            "identified_deficiencies": copy.deepcopy(deficiencies),
            "unresolved_questions": copy.deepcopy(unresolved),
            "additional_evidence_required": copy.deepcopy(additional_needed),
            "recommended_next_cognitive_operation": copy.deepcopy(recommended),
            "hrl_participation": copy.deepcopy(work.get("hrl_participation") or {}),
            "provenance_references": copy.deepcopy(
                work.get("provenance_references") or {}),
            "evaluation_limitations": copy.deepcopy(limitations),
            "reasoning_origin": {
                "deficiency_origins": [
                    {
                        "deficiency_id": d["deficiency_id"],
                        "deficiency_type": d["deficiency_type"],
                        "origin_classification": d["origin_classification"],
                    } for d in deficiencies
                ],
                "distinction_note": (
                    "Original provenance retrieval/reconstruction is separated "
                    "from new native cognitive evaluation operations; final "
                    "assessment mapping is deterministic policy over those "
                    "operation outputs."),
            },
            "read_only_integrity": copy.deepcopy(
                work.get("read_only_integrity") or {}),
        }

    def _unable_record(self, target_decision_id, mode, reason, config):
        evaluation_id = "eval-" + uuid.uuid4().hex[:16]
        original = self.runtime.justify(target_decision_id, "why_decision")
        record = {
            "schema_version": ASSESSMENT_SCHEMA_VERSION,
            "runtime_version": VERSION,
            "evaluation_id": evaluation_id,
            "created_utc": utc_now(),
            "target_decision_id": target_decision_id,
            "target_commitment_id": None,
            "evaluation_objective": EVALUATION_OBJECTIVE,
            "evaluation_mode": mode,
            "control_id": config.get("control_id"),
            "original_justification": original,
            "new_cognitive_operations": [],
            "evidence_reexamined": {},
            "assumptions_identified": [],
            "alternatives_reexamined": [],
            "new_alternatives_generated": [],
            "contradictions_discovered": [],
            "verification_results": [],
            "epistemic_assessment": {
                "primary_assessment": "UNABLE_TO_EVALUATE",
                "assessment_codes": ["UNABLE_TO_EVALUATE"],
                "decision_action_assessment": "MISSING_PROVENANCE_OR_INPUT",
                "interpretation": {
                    "cannot_evaluate": True,
                    "justification_insufficient": True,
                    "conclusion_contradicted": False,
                    "reasoning_defect_with_supported_conclusion": False,
                    "justified_under_incomplete_information": False,
                },
                "by_mode": {},
            },
            "mode_results": {},
            "identified_deficiencies": [],
            "unresolved_questions": [reason],
            "additional_evidence_required": ["restore_missing_historical_provenance"],
            "recommended_next_cognitive_operation": [
                "restore_missing_provenance_or_required_inputs"],
            "hrl_participation": {
                "enabled": bool(self.runtime.hrl.enabled and config.get("hrl_enabled")),
                "status": self.runtime.hrl.status,
                "called": False,
                "calls_delta": 0,
                "available_operations": [],
                "selected_operations": [],
                "planner_traces": [],
                "hrl_outputs": [],
                "deterministic_orchestration_decisions": [],
            },
            "provenance_references": {
                "target_decision_id": target_decision_id,
                "original_justification_status": original.get(
                    "justification_status"),
                "provenance_store_ref": str(
                    self.runtime.provenance_path
                    if self.runtime.provenance_path else None),
            },
            "evaluation_limitations": [reason],
            "reasoning_origin": {
                "deficiency_origins": [],
                "not_discoverable_with_available_competencies": True,
            },
            "read_only_integrity": {},
            "experimental_pass": "NOT_CLAIMED",
        }
        return record

    def evaluate_decision(self, target_decision_id=None,
                          evaluation_mode="BOTH", config=None, persist=True):
        config = self._normalise_config(config)
        if evaluation_mode not in EVALUATION_MODES:
            raise EvaluationError(
                f"unsupported evaluation_mode: {evaluation_mode}; allowed: {EVALUATION_MODES}")
        did = target_decision_id
        if did in (None, "", "latest"):
            did = self._latest_decision_id() or "latest"
        before = self._dependencies()
        record = self.runtime.provenance_record(did)
        snapshot = self.runtime.provenance_snapshot(did)
        if record is None:
            assessment = self._unable_record(
                did, evaluation_mode, "target_decision_provenance_unavailable",
                config)
            assessment["read_only_integrity"] = {
                "state_unchanged": self._dependencies() == before,
                "provenance_unchanged": self._dependencies() == before,
                "original_justification_unchanged": True,
                "commitment_modified": False,
                "automatic_reconsideration_triggered": False,
                "historical_operations_modified": False,
            }
            if persist:
                self.evaluation_store.record_assessment(assessment)
            return copy.deepcopy(assessment)

        evaluation_id = "eval-" + uuid.uuid4().hex[:16]
        requested_modes = (
            ["E1_HISTORICAL", "E2_CURRENT"]
            if evaluation_mode == "BOTH" else [evaluation_mode])
        mode_results = {}
        combined_ops = []
        combined_deficiencies = []
        combined_assumptions = []
        combined_contradictions = []
        combined_unresolved = []
        combined_additional = []
        combined_recommended = []
        combined_limitations = []
        combined_new_alts = []
        combined_alternatives = []
        combined_verifications = []
        combined_evidence = {}
        hrl_modes = []
        for mode in requested_modes:
            work = {
                "evaluation_id": evaluation_id,
                "target_decision_id": did,
                "target_record": record,
                "snapshot": snapshot,
                "evaluation_mode": mode,
                "config": config,
                "allowed_contexts": self._allowed_contexts(record),
                "operation_records": [],
                "read_only_integrity": {},
            }
            operations_catalog = self._operation_catalog(config)
            planner_state = {"target_loaded": True}
            failed = set()
            step = 0
            max_steps = len(operations_catalog) + 3
            hrl_before = self.runtime.hrl.calls()
            planner_traces = []
            selected_ops = []
            unavailable_reason = None
            while "assessment_complete" not in planner_state and step < max_steps:
                step += 1
                planner_trace = None
                ready_names = [
                    name for name, required, produced in operations_catalog
                    if name not in failed and produced not in planner_state
                    and all(req in planner_state for req in required)
                ]
                if config.get("hrl_enabled"):
                    if len(ready_names) > 1:
                        try:
                            selected, planner_trace = self._plan_with_hrl(
                                operations_catalog, planner_state, failed,
                                f"{evaluation_id}:{mode}", step)
                        except EvaluationError as exc:
                            unavailable_reason = str(exc)
                            break
                    elif len(ready_names) == 1:
                        selected = ready_names[0]
                        planner_trace = {
                            "status": "UNIQUE_READY_OPERATION",
                            "hrl_decision": "NO_DECISION_REQUIRED",
                            "selected": selected,
                            "ready": ready_names,
                            "calls_delta": 0,
                        }
                    else:
                        selected = None
                        planner_trace = {
                            "status": "NO_READY_OPERATION",
                            "hrl_decision": "NO_DECISION_REQUIRED",
                            "selected": None,
                            "ready": [],
                            "calls_delta": 0,
                        }
                else:
                    selected = self._next_policy_operation(
                        operations_catalog, planner_state, failed)
                    planner_trace = {
                        "status": "HRL_DISABLED",
                        "selected": selected,
                        "hrl_decision": "NO_HRL_SELECTION_FOR_THIS_CONTROL",
                        "ready": ready_names,
                    }
                if selected is None:
                    unavailable_reason = "operation_dependency_graph_stalled"
                    break
                if planner_trace is not None:
                    planner_traces.append({
                        "step": step,
                        "selected_operation": selected,
                        "trace": copy.deepcopy(planner_trace),
                    })
                produced = next(
                    (p for n, r, p in operations_catalog if n == selected), None)
                if produced is None:
                    unavailable_reason = f"unknown_operation:{selected}"
                    break
                hrl_call_before = self.runtime.hrl.calls()
                started = time.perf_counter()
                try:
                    op_result = self._execute_operation(selected, work, config)
                except Exception as exc:
                    failed.add(selected)
                    op_result = {
                        "status": "failed",
                        "error": f"{type(exc).__name__}: {exc}",
                        "summary": {},
                        "reused_mechanism": None,
                        "is_new_evaluation_operation": selected !=
                            "retrieve_justification",
                    }
                    unavailable_reason = (
                        f"operation_failed:{selected}:{type(exc).__name__}: {exc}")
                    work["operation_records"].append({
                        "operation": selected,
                        "step": step,
                        "status": "failed",
                        "planner": copy.deepcopy(planner_trace),
                        "hrl_calls_before": hrl_call_before,
                        "hrl_calls_after": self.runtime.hrl.calls(),
                        "duration_seconds": round(
                            time.perf_counter() - started, 9),
                        **{k: v for k, v in op_result.items() if k != "status"},
                    })
                    break
                work["operation_records"].append({
                    "operation": selected,
                    "step": step,
                    "status": "completed",
                    "planner": copy.deepcopy(planner_trace),
                    "hrl_calls_before": hrl_call_before,
                    "hrl_calls_after": self.runtime.hrl.calls(),
                    "duration_seconds": round(
                        time.perf_counter() - started, 9),
                    **{k: v for k, v in op_result.items() if k != "status"},
                })
                selected_ops.append(selected)
                planner_state[produced] = True
                if selected == "synthesize_assessment":
                    if isinstance(work.get("mode_assessment"), dict):
                        work["mode_assessment"]["new_cognitive_operations"] = (
                            copy.deepcopy(work["operation_records"]))
                    planner_state["assessment_complete"] = True
                    break
            hrl_after = self.runtime.hrl.calls()
            hrl_mode_summary = {
                "enabled": bool(config.get("hrl_enabled")),
                "engine_enabled": bool(self.runtime.hrl.enabled),
                "status": self.runtime.hrl.status,
                "called": bool(hrl_after > hrl_before),
                "calls_before": int(hrl_before),
                "calls_after": int(hrl_after),
                "calls_delta": int(hrl_after - hrl_before),
                "available_operations": [
                    n for n, _, _ in operations_catalog],
                "selected_operations": selected_ops,
                "planner_traces": planner_traces,
                "hrl_outputs": [
                    {
                        "step": p.get("step"),
                        "selected_operation": p.get("selected_operation"),
                        "planner_status": (p.get("trace") or {}).get("status"),
                        "hrl_decision": (p.get("trace") or {}).get(
                            "hrl_decision"),
                        "selected": (p.get("trace") or {}).get("selected"),
                    } for p in planner_traces
                ],
                "deterministic_orchestration_decisions": [
                    {
                        "step": p.get("step"),
                        "selected_operation": p.get("selected_operation"),
                        "policy_order_fallback": (
                            p.get("trace") or {}).get("policy_order_fallback"),
                    } for p in planner_traces
                    if (p.get("trace") or {}).get("policy_order_fallback")
                    or (p.get("trace") or {}).get("status") == "HRL_DISABLED"
                ],
                "structurally_redundant": bool(
                    config.get("hrl_enabled")
                    and self.runtime.hrl.status == "FROZEN_ACTIVE"
                    and hrl_after == hrl_before),
                "note": (
                    "HRL participates in operation planning only when multiple "
                    "operations are ready; assessment/truth is determined by "
                    "R12 verification and generic epistemic policy. No HRL "
                    "selection of final assessment is simulated."),
            }
            work["hrl_participation"] = hrl_mode_summary
            work["provenance_references"] = {
                "target_decision_id": did,
                "target_record_hash": sha256_obj(record),
                "target_decision_provenance_ref": {
                    "decision_id": did,
                    "evidence_ids": (
                        record.get("provenance_references") or {}).get(
                            "evidence_ids"),
                    "candidate_ids": (
                        record.get("provenance_references") or {}).get(
                            "candidate_ids"),
                    "pre_decision_snapshot_ref": (
                        record.get("provenance_references") or {}).get(
                            "pre_decision_snapshot_ref"),
                    "provenance_store_ref": str(
                        self.runtime.provenance_path
                        if self.runtime.provenance_path else None),
                },
                "historical_evidence_universe_source": (
                    "snapshot_boundary" if mode == "E1_HISTORICAL"
                    else "current_runtime_state"),
                "new_cognitive_operation_steps": selected_ops,
            }
            now = self._dependencies()
            work["read_only_integrity"] = {
                "state_unchanged": now["state_digest"] == before["state_digest"],
                "evidence_unchanged": now["evidence_digest"] == before["evidence_digest"],
                "provenance_store_unchanged": (
                    now["provenance_digest"] == before["provenance_digest"]),
                "original_justification_not_rewritten": True,
                "commitment_modified": False,
                "automatic_reconsideration_triggered": False,
                "historical_operations_modified": False,
                "new_assessment_persisted_separately": bool(persist),
            }
            if unavailable_reason is not None and "mode_assessment" not in work:
                mode_result = self._unable_mode_result(
                    work, unavailable_reason, config)
            else:
                mode_result = work.get("mode_assessment") or self._unable_mode_result(
                    work, "assessment_synthesis_not_completed", config)
            mode_result["read_only_integrity"] = work["read_only_integrity"]
            mode_result["hrl_participation"] = hrl_mode_summary
            mode_result["provenance_references"] = work["provenance_references"]
            mode_results[mode] = mode_result
            hrl_modes.append({"mode": mode, **{
                k: hrl_mode_summary[k] for k in (
                    "enabled", "status", "called", "calls_delta",
                    "available_operations", "selected_operations",
                    "structurally_redundant", "note")}})
            combined_ops.extend([
                {"evaluation_mode": mode, **copy.deepcopy(op)}
                for op in mode_result.get("new_cognitive_operations") or []])
            combined_deficiencies.extend([
                {"evaluation_mode": mode, **copy.deepcopy(d)}
                for d in mode_result.get("identified_deficiencies") or []])
            combined_assumptions.extend(mode_result.get("assumptions_identified") or [])
            combined_contradictions.extend(
                mode_result.get("contradictions_discovered") or [])
            combined_unresolved.extend(
                mode_result.get("unresolved_questions") or [])
            combined_additional.extend(
                mode_result.get("additional_evidence_required") or [])
            combined_recommended.extend(
                mode_result.get("recommended_next_cognitive_operation") or [])
            combined_limitations.extend(
                mode_result.get("evaluation_limitations") or [])
            combined_new_alts.extend(
                mode_result.get("new_alternatives_generated") or [])
            combined_alternatives.extend(
                mode_result.get("alternatives_reexamined") or [])
            combined_verifications.extend(
                mode_result.get("verification_results") or [])
            combined_evidence[mode] = mode_result.get("evidence_reexamined")

        after = self._dependencies()
        read_only = {
            "state_unchanged": after["state_digest"] == before["state_digest"],
            "evidence_unchanged": after["evidence_digest"] == before["evidence_digest"],
            "provenance_store_unchanged": (
                after["provenance_digest"] == before["provenance_digest"]),
            "original_justification_not_rewritten": True,
            "commitment_modified": False,
            "automatic_reconsideration_triggered": False,
            "historical_operations_modified": False,
            "new_assessment_persisted_separately": bool(persist),
        }
        by_mode_summary = {
            mode: {
                "primary_assessment": res["epistemic_assessment"][
                    "primary_assessment"],
                "assessment_codes": res["epistemic_assessment"][
                    "assessment_codes"],
                "decision_action_assessment": res["epistemic_assessment"][
                    "decision_action_assessment"],
            } for mode, res in mode_results.items()
        }
        primary_summary = {
            "requested_mode": evaluation_mode,
            "by_mode": by_mode_summary,
        }
        if len(by_mode_summary) == 1:
            only = next(iter(by_mode_summary.values()))
            primary_summary.update({
                "primary_assessment": only["primary_assessment"],
                "assessment_codes": only["assessment_codes"],
                "decision_action_assessment": only["decision_action_assessment"],
            })
        assessment = {
            "schema_version": ASSESSMENT_SCHEMA_VERSION,
            "runtime_version": VERSION,
            "evaluation_id": evaluation_id,
            "created_utc": utc_now(),
            "target_decision_id": did,
            "target_commitment_id": (
                (record.get("current_commitment") or {}).get("schema_key")
                or (record.get("previous_commitment") or {}).get("schema_key")),
            "evaluation_objective": EVALUATION_OBJECTIVE,
            "evaluation_mode": evaluation_mode,
            "control_id": config.get("control_id"),
            "configuration": copy.deepcopy(config),
            "original_justification": self.runtime.justify(did, "why_decision"),
            "new_cognitive_operations": combined_ops,
            "evidence_reexamined": combined_evidence,
            "assumptions_identified": combined_assumptions,
            "alternatives_reexamined": combined_alternatives,
            "new_alternatives_generated": combined_new_alts,
            "contradictions_discovered": combined_contradictions,
            "verification_results": combined_verifications,
            "epistemic_assessment": primary_summary,
            "mode_results": mode_results,
            "identified_deficiencies": combined_deficiencies,
            "unresolved_questions": sorted(set(
                str(x) for x in combined_unresolved)),
            "additional_evidence_required": sorted(set(
                str(x) for x in combined_additional)),
            "recommended_next_cognitive_operation": sorted(set(
                str(x) for x in combined_recommended)),
            "hrl_participation": {
                "modes": hrl_modes,
                "any_hrl_called": any(x.get("called") for x in hrl_modes),
                "any_hrl_selected_operation": any(
                    (p.get("trace") or {}).get("hrl_decision") == "HRL_SELECTED"
                    or (p.get("trace") or {}).get("status")
                    == "HRL_SELECTED_OPERATION"
                    for res in mode_results.values()
                    for p in ((res.get("hrl_participation") or {}).get(
                        "planner_traces") or [])),
                "note": (
                    "Actual HRL planner calls/outputs are recorded per mode; "
                    "no final assessment is attributed to HRL selection."),
            },
            "provenance_references": {
                "target_decision_id": did,
                "target_record_hash": sha256_obj(record),
                "snapshot_ref": (
                    record.get("provenance_references") or {}).get(
                        "pre_decision_snapshot_ref"),
                "provenance_store_ref": str(
                    self.runtime.provenance_path
                    if self.runtime.provenance_path else None),
                "original_justification_references": (
                    record.get("provenance_references") or {}),
                "per_mode": {
                    mode: res.get("provenance_references")
                    for mode, res in mode_results.items()
                },
            },
            "evaluation_limitations": sorted(set(
                str(x) for x in combined_limitations)),
            "reasoning_origin": {
                "per_mode": {
                    mode: res.get("reasoning_origin")
                    for mode, res in mode_results.items()
                },
                "deficiency_origins": [
                    {
                        "evaluation_mode": d.get("evaluation_mode"),
                        "deficiency_id": d.get("deficiency_id"),
                        "deficiency_type": d.get("deficiency_type"),
                        "origin_classification": d.get("origin_classification"),
                    } for d in combined_deficiencies
                ],
                "new_cognitive_operations_count": sum(
                    1 for op in combined_ops
                    if op.get("is_new_evaluation_operation")),
                "historical_retrieval_count": sum(
                    1 for op in combined_ops
                    if op.get("operation") == "retrieve_justification"),
            },
            "read_only_integrity": read_only,
            "experimental_pass": "NOT_CLAIMED",
        }
        if persist:
            self.evaluation_store.record_assessment(assessment)
        return copy.deepcopy(assessment)

    def _unable_mode_result(self, work, reason, config):
        return {
            "evaluation_mode": work["evaluation_mode"],
            "target_decision_id": work["target_decision_id"],
            "original_justification_retrieved": bool(
                work.get("original_justification")),
            "new_cognitive_operations": copy.deepcopy(
                work.get("operation_records") or []),
            "evidence_reexamined": copy.deepcopy(
                work.get("evidence_reexamined") or {}),
            "assumptions_identified": [],
            "alternatives_reexamined": copy.deepcopy(
                work.get("alternatives_reexamined") or []),
            "new_alternatives_generated": [],
            "contradictions_discovered": [],
            "verification_results": copy.deepcopy(
                work.get("verification_results") or []),
            "epistemic_assessment": {
                "primary_assessment": "UNABLE_TO_EVALUATE",
                "assessment_codes": ["UNABLE_TO_EVALUATE"],
                "decision_action_assessment": "EVALUATION_NOT_COMPLETED",
                "interpretation": {
                    "cannot_evaluate": True,
                    "reason": reason,
                },
            },
            "identified_deficiencies": [],
            "unresolved_questions": [reason],
            "additional_evidence_required": ["restore_required_evaluation_inputs"],
            "recommended_next_cognitive_operation": [
                "restore_required_inputs_or_run_with_supported_control"],
            "hrl_participation": copy.deepcopy(
                work.get("hrl_participation") or {}),
            "provenance_references": copy.deepcopy(
                work.get("provenance_references") or {}),
            "evaluation_limitations": [reason],
            "reasoning_origin": {
                "deficiency_origins": [],
                "not_discoverable_with_available_competencies": True,
            },
            "read_only_integrity": copy.deepcopy(
                work.get("read_only_integrity") or {}),
        }

    # ---------------- acquired knowledge / learning foundation --------------
    def evaluate_acquired_knowledge(self, tokens=None, schema_key=None,
                                    config=None, persist=True):
        config = self._normalise_config(config)
        before = self._dependencies()
        matches = []
        if tokens is not None:
            matches = self.runtime._matching_schemas(list(tokens))
        if not matches and schema_key is not None:
            for schema in self.runtime.r12.schemas.values():
                if str(self._bmod.schema_key_str(
                        self.r12_mod, schema)) == str(schema_key):
                    matches = [schema]
                    break
        if not matches and tokens is None and schema_key is None:
            matches = list(self.runtime.r12.schemas.values())
        evaluation_id = "eval-" + uuid.uuid4().hex[:16]
        if not matches:
            assessment = {
                "schema_version": ASSESSMENT_SCHEMA_VERSION,
                "runtime_version": VERSION,
                "evaluation_id": evaluation_id,
                "created_utc": utc_now(),
                "target_decision_id": None,
                "target_commitment_id": schema_key,
                "evaluation_objective": "EVALUATE_ACQUIRED_KNOWLEDGE",
                "evaluation_mode": "E2_CURRENT",
                "control_id": config.get("control_id"),
                "original_justification": None,
                "new_cognitive_operations": [],
                "evidence_reexamined": {},
                "assumptions_identified": [],
                "alternatives_reexamined": [],
                "new_alternatives_generated": [],
                "contradictions_discovered": [],
                "verification_results": [],
                "epistemic_assessment": {
                    "primary_assessment": "UNABLE_TO_EVALUATE",
                    "assessment_codes": ["UNABLE_TO_EVALUATE"],
                    "decision_action_assessment": "NO_MATCHING_ACQUIRED_COMMITMENT",
                    "by_mode": {},
                },
                "mode_results": {},
                "identified_deficiencies": [],
                "unresolved_questions": ["no_matching_acquired_schema"],
                "additional_evidence_required": ["public_acquisition_experiences"],
                "recommended_next_cognitive_operation": ["acquire_or_specify_commitment"],
                "hrl_participation": {"called": False, "status": self.runtime.hrl.status},
                "provenance_references": {},
                "evaluation_limitations": ["no_matching_acquired_commitment"],
                "reasoning_origin": {"deficiency_origins": []},
                "read_only_integrity": {
                    "state_unchanged": self._dependencies() == before,
                    "provenance_store_unchanged": self._dependencies() == before,
                    "commitment_modified": False,
                    "automatic_reconsideration_triggered": False,
                },
                "experimental_pass": "NOT_CLAIMED",
            }
            if persist:
                self.evaluation_store.record_assessment(assessment)
            return copy.deepcopy(assessment)
        schema = matches[0]
        schema_key_str = str(self._bmod.schema_key_str(self.r12_mod, schema))
        hyp = self._bmod.schema_to_hypothesis(schema)
        all_records = self._current_evidence()
        allowed_contexts = self.runtime.state.get(
            "commitment_contexts", {}).get(schema_key_str) or ["default"]
        reassessed = self._assess_evidence_records(
            all_records, list(allowed_contexts))
        applicable = reassessed["independent_records"]
        if config.get("retrieval_only"):
            mode_result = {
                "evaluation_mode": "E2_CURRENT",
                "target_decision_id": None,
                "original_justification_retrieved": False,
                "new_cognitive_operations": [{
                    "operation": "retrieve_acquired_schema_record",
                    "status": "completed",
                    "is_new_evaluation_operation": False,
                    "reused_mechanism": "R12 schema state retrieval",
                }],
                "evidence_reexamined": {},
                "assumptions_identified": [],
                "alternatives_reexamined": [],
                "new_alternatives_generated": [],
                "contradictions_discovered": [],
                "verification_results": [],
                "epistemic_assessment": {
                    "primary_assessment": "UNABLE_TO_EVALUATE",
                    "assessment_codes": ["UNABLE_TO_EVALUATE"],
                    "decision_action_assessment": "RETRIEVAL_ONLY_NO_NEW_EVALUATION",
                    "interpretation": {"cannot_evaluate": True},
                },
                "identified_deficiencies": [],
                "unresolved_questions": ["acquired_knowledge_evaluation_not_performed"],
                "additional_evidence_required": [],
                "recommended_next_cognitive_operation": [
                    "run_acquired_knowledge_self_evaluation_control_B_or_C"],
                "hrl_participation": {
                    "enabled": False, "called": False,
                    "status": self.runtime.hrl.status,
                    "available_operations": [],
                    "selected_operations": [],
                    "planner_traces": [],
                },
                "provenance_references": {
                    "schema_key": schema_key_str,
                    "schema_evidence_ids": list(schema.get("evidence_ids") or []),
                },
                "evaluation_limitations": ["retrieval_only_control_A"],
                "reasoning_origin": {"deficiency_origins": []},
                "read_only_integrity": {
                    "state_unchanged": self._dependencies() == before,
                    "provenance_store_unchanged": self._dependencies() == before,
                    "commitment_modified": False,
                    "automatic_reconsideration_triggered": False,
                },
            }
            mode_results = {"E2_CURRENT": mode_result}
        else:
            verification = self._verify_candidate(hyp, applicable)
            support_ids = verification["support_evidence_ids"]
            schema_evidence_ids = set(schema.get("evidence_ids") or [])
            transfer_ids = [
                eid for eid in support_ids if eid not in schema_evidence_ids]
            required = self.required_corroboration
            support_count = verification["support_count"]
            contradiction_count = verification["contradiction_count"]
            deficiencies = []
            codes = []
            assumptions = []
            additional = []
            if contradiction_count > support_count or (
                    support_count == 0 and contradiction_count >= required):
                codes.append("CONTRADICTED")
                deficiencies.append({
                    "deficiency_id": "def-" + uuid.uuid4().hex[:12],
                    "deficiency_type": "acquired_commitment_contradicted",
                    "description": "Current independent applicable evidence contradicts the acquired schema.",
                    "references": verification["contradiction_evidence_ids"],
                    "origin_classification": [
                        "RETRIEVED_FROM_HISTORICAL_MEMORY",
                        "NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS",
                        "INFERRED_BY_DETERMINISTIC_ASSESSMENT_POLICY",
                    ],
                })
            if support_count == 0 or support_count < required:
                codes.append("INSUFFICIENT_EVIDENCE")
                if support_count > 0:
                    codes.append("PARTIALLY_JUSTIFIED")
                additional.append(
                    "additional_independent_public_observation_supporting_acquired_schema")
                deficiencies.append({
                    "deficiency_id": "def-" + uuid.uuid4().hex[:12],
                    "deficiency_type": "insufficient_support_for_acquired_knowledge",
                    "description": f"Acquired schema has {support_count} independent applicable support item(s), below threshold {required}.",
                    "references": support_ids or [schema_key_str],
                    "origin_classification": [
                        "RETRIEVED_FROM_HISTORICAL_MEMORY",
                        "NEWLY_DISCOVERED_THROUGH_NATIVE_COGNITIVE_OPERATIONS",
                        "INFERRED_BY_DETERMINISTIC_ASSESSMENT_POLICY",
                    ],
                })
            if contradiction_count > 0 and contradiction_count <= support_count:
                assumptions.append({
                    "assumption": "recorded_evidence_not_contradicted",
                    "basis": "contradictory evidence present but not dominant",
                })
            if not transfer_ids:
                additional.append(
                    "unseen_public_observation_supporting_transfer_beyond_observed_examples")
            if support_count >= required and "CONTRADICTED" not in codes \
                    and "INSUFFICIENT_EVIDENCE" not in codes:
                codes.append("JUSTIFIED")
            if not transfer_ids:
                codes.append("REQUIRES_ADDITIONAL_EVIDENCE")
            primary = self._choose_primary(codes) or "PARTIALLY_JUSTIFIED"
            mode_result = {
                "evaluation_mode": "E2_CURRENT",
                "target_decision_id": None,
                "original_justification_retrieved": False,
                "new_cognitive_operations": [
                    {
                        "operation": "reassess_acquired_knowledge_evidence",
                        "status": "completed",
                        "is_new_evaluation_operation": True,
                        "reused_mechanism": "R12 ObservableVerifier + NEXUS-173-C/B evidence/context helpers",
                        "summary": {
                            "raw_evidence": reassessed["raw_record_count"],
                            "independent_applicable": reassessed[
                                "independent_record_count"],
                        },
                    },
                    {
                        "operation": "verify_acquired_schema_against_observations",
                        "status": "completed",
                        "is_new_evaluation_operation": True,
                        "reused_mechanism": "R12 ObservableVerifier/apply_hypothesis",
                        "summary": {
                            "support_count": support_count,
                            "contradiction_count": contradiction_count,
                        },
                    },
                ],
                "evidence_reexamined": reassessed,
                "assumptions_identified": assumptions,
                "alternatives_reexamined": [],
                "new_alternatives_generated": [],
                "contradictions_discovered": [
                    {
                        "type": "contradictory_evidence_against_acquired_schema",
                        "evidence_id": eid,
                        "already_recorded": False,
                    } for eid in verification["contradiction_evidence_ids"]
                ],
                "verification_results": [verification],
                "epistemic_assessment": {
                    "primary_assessment": primary,
                    "assessment_codes": sorted(set(codes)),
                    "decision_action_assessment": "ACQUIRED_KNOWLEDGE_EPISTEMIC_ASSESSMENT",
                    "interpretation": {
                        "acquired_knowledge_supported": support_count >= required,
                        "evidence_insufficient": support_count < required,
                        "contradicted": "CONTRADICTED" in codes,
                        "transfer_established": bool(transfer_ids),
                        "applicability_limited_to_observed_examples": not bool(
                            transfer_ids),
                        "cannot_evaluate": False,
                    },
                },
                "identified_deficiencies": deficiencies,
                "unresolved_questions": [
                    "transfer_to_unseen_examples_not_established"
                ] if not transfer_ids else [],
                "additional_evidence_required": additional,
                "recommended_next_cognitive_operation": self._recommendations(codes),
                "hrl_participation": {
                    "enabled": bool(config.get("hrl_enabled")),
                    "status": self.runtime.hrl.status,
                    "called": False,
                    "calls_delta": 0,
                    "available_operations": [],
                    "selected_operations": [],
                    "planner_traces": [],
                    "note": "No multi-operation tie required HRL selection for this acquired-knowledge check.",
                },
                "provenance_references": {
                    "schema_key": schema_key_str,
                    "schema_evidence_ids": list(schema.get("evidence_ids") or []),
                    "supporting_evidence_ids": support_ids,
                    "transfer_evidence_ids": transfer_ids,
                    "provenance_store_ref": str(
                        self.runtime.provenance_path
                        if self.runtime.provenance_path else None),
                },
                "evaluation_limitations": [
                    "acquired_knowledge_evaluation_bound_to_current_recorded_public_evidence",
                    "no_unrestricted_natural_language_or_new_language_learning",
                ],
                "reasoning_origin": {
                    "deficiency_origins": [
                        {
                            "deficiency_id": d["deficiency_id"],
                            "deficiency_type": d["deficiency_type"],
                            "origin_classification": d["origin_classification"],
                        } for d in deficiencies
                    ],
                    "distinction_note": (
                        "Acquisition was performed by existing native learning "
                        "(R12 discover/bootstrap); this evaluation performs new "
                        "evidence/support verification on the acquired schema."),
                },
                "read_only_integrity": {
                    "state_unchanged": self._dependencies() == before,
                    "provenance_store_unchanged": self._dependencies() == before,
                    "commitment_modified": False,
                    "automatic_reconsideration_triggered": False,
                },
            }
            mode_results = {"E2_CURRENT": mode_result}
        acquired_payload = {
            "schema_key": schema_key_str,
            "acquired_knowledge": {
                "length": int(schema.get("length", 0)),
                "roles": list(schema.get("roles") or []),
                "role_positions": {
                    str(k): int(v)
                    for k, v in (schema.get("role_positions") or {}).items()},
                "open_tokens": dict(schema.get("open_tokens") or {}),
                "source": schema.get("source"),
                "evidence_ids_at_acquisition": list(
                    schema.get("evidence_ids") or []),
            },
            "prediction_for_target_tokens": (
                self.runtime.query(list(tokens)) if tokens is not None else None),
            "supporting_observations": copy.deepcopy(
                mode_result.get("verification_results") or []),
            "applicability_scope": (
                "R12 positional role/delta schema; applicability limited to "
                "contexts/examples supported by public evidence unless independent "
                "transfer evidence is present"),
            "transfer_evidence_required": not bool(
                ((mode_result.get("provenance_references") or {}).get(
                    "transfer_evidence_ids"))),
            "sufficiently_justified": bool(
                mode_result["epistemic_assessment"][
                    "interpretation"].get("acquired_knowledge_supported")),
            "additional_evidence_required": copy.deepcopy(
                mode_result.get("additional_evidence_required") or []),
        }
        evaluation = {
            "schema_version": ASSESSMENT_SCHEMA_VERSION,
            "runtime_version": VERSION,
            "evaluation_id": evaluation_id,
            "created_utc": utc_now(),
            "target_decision_id": None,
            "target_commitment_id": schema_key_str,
            "evaluation_objective": "EVALUATE_ACQUIRED_KNOWLEDGE",
            "evaluation_mode": "E2_CURRENT",
            "control_id": config.get("control_id"),
            "configuration": copy.deepcopy(config),
            "original_justification": None,
            "new_cognitive_operations": mode_result.get(
                "new_cognitive_operations") or [],
            "evidence_reexamined": {"E2_CURRENT": mode_result.get(
                "evidence_reexamined")},
            "assumptions_identified": mode_result.get(
                "assumptions_identified") or [],
            "alternatives_reexamined": [],
            "new_alternatives_generated": [],
            "contradictions_discovered": mode_result.get(
                "contradictions_discovered") or [],
            "verification_results": mode_result.get(
                "verification_results") or [],
            "epistemic_assessment": {
                "requested_mode": "E2_CURRENT",
                "by_mode": {
                    "E2_CURRENT": {
                        "primary_assessment": mode_result[
                            "epistemic_assessment"]["primary_assessment"],
                        "assessment_codes": mode_result[
                            "epistemic_assessment"]["assessment_codes"],
                        "decision_action_assessment": mode_result[
                            "epistemic_assessment"]["decision_action_assessment"],
                    }
                },
                "primary_assessment": mode_result[
                    "epistemic_assessment"]["primary_assessment"],
                "assessment_codes": mode_result[
                    "epistemic_assessment"]["assessment_codes"],
                "decision_action_assessment": mode_result[
                    "epistemic_assessment"]["decision_action_assessment"],
            },
            "mode_results": mode_results,
            "acquired_knowledge_evaluation": acquired_payload,
            "identified_deficiencies": mode_result.get(
                "identified_deficiencies") or [],
            "unresolved_questions": mode_result.get(
                "unresolved_questions") or [],
            "additional_evidence_required": mode_result.get(
                "additional_evidence_required") or [],
            "recommended_next_cognitive_operation": mode_result.get(
                "recommended_next_cognitive_operation") or [],
            "hrl_participation": mode_result.get("hrl_participation") or {},
            "provenance_references": mode_result.get(
                "provenance_references") or {},
            "evaluation_limitations": mode_result.get(
                "evaluation_limitations") or [],
            "reasoning_origin": mode_result.get("reasoning_origin") or {},
            "read_only_integrity": mode_result.get("read_only_integrity") or {},
            "experimental_pass": "NOT_CLAIMED",
        }
        if persist:
            self.evaluation_store.record_assessment(evaluation)
        return copy.deepcopy(evaluation)


def validate_assessment_record(record):
    errors = []
    if not isinstance(record, dict):
        return ["assessment_not_object"]
    required = (
        "schema_version", "evaluation_id", "target_decision_id",
        "evaluation_objective", "evaluation_mode", "original_justification",
        "new_cognitive_operations", "evidence_reexamined",
        "assumptions_identified", "alternatives_reexamined",
        "new_alternatives_generated", "contradictions_discovered",
        "verification_results", "epistemic_assessment",
        "identified_deficiencies", "unresolved_questions",
        "additional_evidence_required",
        "recommended_next_cognitive_operation", "hrl_participation",
        "provenance_references", "evaluation_limitations",
        "read_only_integrity",
    )
    for key in required:
        if key not in record:
            errors.append(f"missing:{key}")
    if record.get("schema_version") != ASSESSMENT_SCHEMA_VERSION:
        errors.append("schema_version_mismatch")
    assessment = record.get("epistemic_assessment") or {}
    if not isinstance(assessment, dict):
        errors.append("epistemic_assessment_not_object")
    else:
        codes = assessment.get("assessment_codes")
        if codes is not None and not isinstance(codes, list):
            errors.append("assessment_codes_not_list")
        if assessment.get("primary_assessment") is not None and \
                assessment.get("primary_assessment") not in ASSESSMENT_CODES:
            errors.append("invalid_primary_assessment")
        for code in codes or []:
            if code not in ASSESSMENT_CODES:
                errors.append(f"invalid_assessment_code:{code}")
    if record.get("read_only_integrity") and \
            record["read_only_integrity"].get("commitment_modified") is True:
        errors.append("read_only_violation_commitment_modified")
    if record.get("read_only_integrity") and \
            record["read_only_integrity"].get(
                "automatic_reconsideration_triggered") is True:
        errors.append("read_only_violation_automatic_reconsideration")
    return errors
