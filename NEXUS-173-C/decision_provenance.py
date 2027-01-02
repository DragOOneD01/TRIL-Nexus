#!/usr/bin/env python3
"""NEXUS-173-C decision provenance store and native self-justification builder.

This module is an additive versioned layer over NEXUS-173-B. It does not modify
NEXUS-173-B or frozen native source. It stores actual execution provenance and
produces structured self-justifications derived only from recorded native
evidence, commitments, operations, verification results and HRL traces.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path

VERSION = "NEXUS-173-C"
PROVENANCE_SCHEMA_VERSION = "nexus-173c-decision-provenance/1"
JUSTIFICATION_SCHEMA_VERSION = "nexus-173c-justification/1"
REASSESSMENT_SCHEMA_VERSION = "nexus-173c-later-reassessment/1"
STORE_VERSION = "nexus-173c-provenance-store/1"
JUSTIFICATION_STATUSES = (
    "COMPLETE", "PARTIAL", "INSUFFICIENT_PROVENANCE", "UNAVAILABLE",
)
JUSTIFICATION_REQUIRED_FIELDS = (
    "justification_version",
    "decision_id",
    "decision",
    "previous_commitment",
    "current_commitment",
    "supporting_evidence",
    "contradictory_evidence",
    "excluded_evidence",
    "evaluated_alternatives",
    "verification_results",
    "executed_cognitive_operations",
    "decision_mechanisms",
    "hrl_participation",
    "decision_basis",
    "remaining_uncertainty",
    "reconsideration_conditions",
    "provenance_references",
    "justification_status",
    "completeness",
    "justification_origin",
)
QUERY_KINDS = (
    "why_decision",
    "why_retain",
    "why_revise",
    "why_retract",
    "why_abstain",
    "why_request_evidence",
    "supporting_evidence",
    "alternatives_considered",
    "alternatives_rejected",
    "remaining_uncertainty",
    "what_would_reconsider",
    "hrl_participation",
    "mechanism_final",
)
REQUIRED_JUSTIFICATION_FIELDS = (
    "decision_id",
    "selected_outcome",
    "decision_mechanisms",
    "deterministic_policy_participation",
    "executed_cognitive_operations",
    "verification_results",
    "supporting_evidence",
    "provenance_references",
)
OPTIONAL_COMPLETENESS_FIELDS = (
    "objective",
    "previous_commitment",
    "current_commitment",
    "observations_available",
    "evidence_considered",
    "contradictory_evidence",
    "excluded_evidence",
    "conflicts_detected",
    "hypotheses_generated",
    "evaluated_alternatives",
    "decision_basis",
    "hrl_participation",
    "remaining_uncertainty",
    "reconsideration_conditions",
    "commitment_changes",
)


class ProvenanceError(RuntimeError):
    pass


class JustificationError(RuntimeError):
    pass


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def sha256_obj(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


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


def empty_store():
    return {
        "store_version": STORE_VERSION,
        "records": {},
        "snapshots": {},
        "interventions": [],
        "instrumentation_events": [],
    }


class DecisionProvenanceStore:
    """Atomic, integrity-checked local provenance store (separate from B state)."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.data = empty_store()
        self.loaded_from_disk = False
        self.last_error = None
        if self.path is not None and self.path.is_file():
            self.load(self.path)

    def _bundle(self):
        body = copy.deepcopy(self.data)
        body["integrity_sha256"] = sha256_obj(body)
        return body

    def load(self, path=None):
        target = Path(path) if path is not None else self.path
        if target is None:
            raise ProvenanceError("no provenance store path supplied")
        raw = json.loads(target.read_text(encoding="utf-8"))
        if raw.get("store_version") != STORE_VERSION:
            raise ProvenanceError("provenance store version mismatch")
        expected = raw.get("integrity_sha256")
        body = {k: v for k, v in raw.items() if k != "integrity_sha256"}
        if sha256_obj(body) != expected:
            raise ProvenanceError("provenance store integrity mismatch")
        if body.get("store_version") != STORE_VERSION:
            raise ProvenanceError("provenance store nested version mismatch")
        self.data = body
        self.loaded_from_disk = True
        self.last_error = None
        if path is not None and self.path is None:
            self.path = Path(path)
        return self

    def save(self, path=None):
        target = Path(path) if path is not None else self.path
        if target is None:
            # In-memory store: native justification still works without a file
            # path; persistence is only attempted when a path was supplied.
            return self
        _atomic_write_json(target, self._bundle())
        if self.path is None and path is not None:
            self.path = Path(path)
        return self

    def record_decision(self, record, pre_decision_snapshot=None):
        if not isinstance(record, dict) or not record.get("decision_id"):
            raise ProvenanceError("decision provenance record requires decision_id")
        decision_id = str(record["decision_id"])
        self.data["records"][decision_id] = copy.deepcopy(record)
        if pre_decision_snapshot is not None:
            self.data["snapshots"][decision_id] = copy.deepcopy(pre_decision_snapshot)
        self.save()
        return decision_id

    def record_intervention(self, result):
        if not isinstance(result, dict):
            raise ProvenanceError("intervention result must be an object")
        self.data["interventions"].append(copy.deepcopy(result))
        self.save()
        return len(self.data["interventions"]) - 1

    def record_instrumentation_event(self, event):
        self.data["instrumentation_events"].append(copy.deepcopy(event))
        if self.path is not None:
            try:
                self.save()
            except Exception:
                pass
        return event

    def get_record(self, decision_id):
        return copy.deepcopy(self.data["records"].get(str(decision_id)))

    def get_snapshot(self, decision_id):
        return copy.deepcopy(self.data["snapshots"].get(str(decision_id)))

    def interventions_for(self, decision_id):
        return [copy.deepcopy(x) for x in self.data.get("interventions", [])
                if x.get("decision_id") == str(decision_id)]

    def clone_isolated(self):
        clone = DecisionProvenanceStore(path=None)
        clone.data = copy.deepcopy(self.data)
        clone.loaded_from_disk = self.loaded_from_disk
        return clone

    def remove_record_isolated(self, decision_id):
        clone = self.clone_isolated()
        clone.data["records"].pop(str(decision_id), None)
        clone.data["snapshots"].pop(str(decision_id), None)
        return clone


def compute_justification_status(record):
    """Return (status, missing_required, missing_optional, notes)."""
    if record is None:
        return "UNAVAILABLE", ["decision_provenance_record"], [], [
            "no recorded provenance exists for this decision_id",
        ]
    missing_required = []
    for key in REQUIRED_JUSTIFICATION_FIELDS:
        if key not in record or record.get(key) is None:
            missing_required.append(key)
    missing_optional = []
    for key in OPTIONAL_COMPLETENESS_FIELDS:
        if key not in record or record.get(key) is None:
            missing_optional.append(key)
    notes = []
    if missing_required:
        return "INSUFFICIENT_PROVENANCE", missing_required, missing_optional, [
            "required provenance fields missing; no fabricated justification is supplied",
        ]
    if record.get("provenance_completeness") == "INSUFFICIENT_PROVENANCE":
        return "INSUFFICIENT_PROVENANCE", missing_required, missing_optional, [
            "record was explicitly marked insufficient provenance",
        ]
    # Verify core references are present and non-empty where executable decisions
    # have operations; empty supporting evidence is allowed for abstain/request.
    refs = record.get("provenance_references") or {}
    if not isinstance(refs, dict) or not refs.get("decision_id"):
        return "INSUFFICIENT_PROVENANCE", ["provenance_references.decision_id"], missing_optional, [
            "decision provenance reference binding missing",
        ]
    if missing_optional or record.get("provenance_completeness") == "PARTIAL":
        return "PARTIAL", missing_required, missing_optional, [
            "recorded provenance is partial; available claims remain traceable",
        ]
    return "COMPLETE", [], [], [
        "all required/optional recorded provenance fields are present",
    ]


def _evidence_ref(entry):
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return entry.get("evidence_id") or entry.get("id") or entry.get("evidence_digest")
    return None


def _record_evidence_catalog(record):
    catalog = {}
    for key in ("observations_available", "evidence_considered",
                "supporting_evidence", "contradictory_evidence",
                "excluded_evidence"):
        for item in record.get(key) or []:
            if isinstance(item, dict):
                eid = item.get("evidence_id") or item.get("id")
                if eid:
                    catalog[str(eid)] = copy.deepcopy(item)
    return catalog


def _claim(claim_id, claim_text, basis_type, references, traceable=True,
           status="TRACEABLE"):
    return {
        "claim_id": claim_id,
        "claim": claim_text,
        "basis_type": basis_type,
        "references": list(references or []),
        "traceable": bool(traceable),
        "status": status,
        "origin": "RECORDED_NATIVE_EXECUTION_PROVENANCE",
    }


def _normalise_request_kind(kind):
    if kind not in QUERY_KINDS:
        raise JustificationError(
            f"unsupported justification request kind: {kind!r}; "
            f"supported: {list(QUERY_KINDS)}")
    return kind


def build_justification(store, decision_id, request_kind="why_decision",
                        later_reassessment=False, provenance_origin="PERSISTED_OR_LIVE_RECORD"):
    """Build a structured justification from actual recorded provenance only."""
    kind = _normalise_request_kind(request_kind)
    decision_id = str(decision_id)
    record = store.get_record(decision_id) if store is not None else None
    status, missing_req, missing_opt, notes = compute_justification_status(record)
    interventions = store.interventions_for(decision_id) if store is not None else []

    if record is None:
        base = {
            "justification_version": JUSTIFICATION_SCHEMA_VERSION,
            "decision_id": decision_id,
            "decision": None,
            "previous_commitment": None,
            "current_commitment": None,
            "supporting_evidence": [],
            "contradictory_evidence": [],
            "excluded_evidence": [],
            "evaluated_alternatives": [],
            "verification_results": [],
            "executed_cognitive_operations": [],
            "decision_mechanisms": [],
            "hrl_participation": {
                "participated": False,
                "status": "UNAVAILABLE_PROVENANCE",
                "causal_status": "UNKNOWN_PENDING_INTERVENTION",
            },
            "decision_basis": {
                "requested_kind": kind,
                "summary": "No recorded decision provenance is available for this decision_id.",
                "claims": [_claim(
                    "j-missing", "No recorded decision provenance is available.",
                    "missing_provenance", ["decision_provenance_record_absent"],
                    traceable=False, status="MISSING_PROVENANCE")],
                "final_outcome_mechanism": None,
            },
            "remaining_uncertainty": {
                "status": "INSUFFICIENT_PROVENANCE",
                "notes": notes,
            },
            "reconsideration_conditions": [],
            "provenance_references": {"decision_id": decision_id,
                                      "missing_provenance": True},
            "provenance_categories": {
                "available_at_decision_time": [],
                "examined_by_learner": [],
                "used_by_decision_mechanism": [],
                "causally_decisive_by_intervention": [],
                "causal_role_unknown_or_not_established": [],
                "causal_status": "UNAVAILABLE_PROVENANCE",
            },
            "justification_status": "UNAVAILABLE",
            "completeness": {
                "status": "UNAVAILABLE",
                "missing_required": missing_req,
                "missing_optional": missing_opt,
                "notes": notes,
            },
            "justification_origin": {
                "original_decision_provenance": False,
                "later_reassessment": bool(later_reassessment),
                "new_reasoning_performed": False,
                "cold_reload_persisted_provenance": provenance_origin,
            },
            "request": {"kind": kind},
        }
        if later_reassessment:
            base["later_reassessment"] = build_reassessment_summary(
                None, interventions, provenance_origin=provenance_origin)
        return base

    evidence_catalog = _record_evidence_catalog(record)
    outcome = record.get("selected_outcome")
    prior = record.get("previous_commitment")
    current = record.get("current_commitment")
    selected_cand = record.get("selected_candidate") or {}
    policy = record.get("deterministic_policy_participation") or {}
    hrl = record.get("hrl_participation") or {}
    basis = record.get("decision_basis") or {}
    refs = record.get("provenance_references") or {}
    supporting = list(record.get("supporting_evidence") or [])
    contradictory = list(record.get("contradictory_evidence") or [])
    excluded = list(record.get("excluded_evidence") or [])
    alternatives = list(record.get("evaluated_alternatives") or [])
    verification = list(record.get("verification_results") or [])
    operations = list(record.get("executed_cognitive_operations") or [])
    mechanisms = list(record.get("decision_mechanisms") or [])
    uncertainty = copy.deepcopy(record.get("remaining_uncertainty") or {})
    reconsider = copy.deepcopy(record.get("reconsideration_conditions") or [])

    # Validate references used by claims against recorded provenance catalog/sets.
    known_evidence = set(evidence_catalog) | {str(x) for x in refs.get("evidence_ids") or []}
    claim_items = []

    if kind in ("why_decision", "why_retain", "why_revise", "why_retract",
                "why_abstain", "why_request_evidence"):
        expected_outcome = {
            "why_retain": "RETAIN", "why_revise": "REVISE",
            "why_retract": "RETRACT", "why_abstain": "ABSTAIN",
            "why_request_evidence": "REQUEST_EVIDENCE",
        }.get(kind)
        if expected_outcome and outcome != expected_outcome:
            text = (f"Recorded decision outcome is {outcome}; no {expected_outcome} "
                    "decision provenance exists for this decision_id.")
        else:
            text = basis.get("summary") or policy.get("outcome_mapping_reason") or (
                f"Recorded decision {decision_id} selected outcome {outcome}.")
        basis_type = "recorded_decision_basis" if basis.get("summary") else "recorded_policy_and_outcome"
        refs_list = [decision_id]
        if basis.get("summary_references"):
            refs_list.extend(basis.get("summary_references") or [])
        claim_items.append(_claim(
            "j-decision", text, basis_type, refs_list,
            traceable=bool(basis or policy or outcome)))
    elif kind == "supporting_evidence":
        if supporting:
            ids = [_evidence_ref(x) for x in supporting]
            text = ("Recorded supporting evidence for the selected outcome: " +
                    ", ".join(str(x) for x in ids if x is not None) + ".")
            traceable = all(x in known_evidence for x in ids if x is not None)
            claim_items.append(_claim(
                "j-supporting-evidence", text, "recorded_evidence_verification",
                [x for x in ids if x is not None], traceable=traceable))
        else:
            claim_items.append(_claim(
                "j-supporting-evidence-empty",
                f"No supporting-evidence items were recorded for outcome {outcome}; "
                "no supporting evidence is fabricated.",
                "recorded_evidence_set_empty", [decision_id], traceable=True))
    elif kind == "alternatives_considered":
        if alternatives:
            ids = [a.get("candidate_id") for a in alternatives if isinstance(a, dict)]
            claim_items.append(_claim(
                "j-alternatives-considered",
                f"Recorded evaluated alternatives/candidates: {ids}.",
                "recorded_verification_evaluations",
                [str(x) for x in ids if x is not None] or [decision_id]))
        else:
            claim_items.append(_claim(
                "j-alternatives-considered-empty",
                "No evaluated alternatives were recorded for this decision.",
                "recorded_alternatives_empty", [decision_id]))
    elif kind == "alternatives_rejected":
        rejected = [a for a in alternatives
                    if isinstance(a, dict) and a.get("candidate_id") != selected_cand.get("candidate_id")]
        if rejected:
            desc = [{
                "candidate_id": a.get("candidate_id"),
                "support_count": a.get("support_count"),
                "contradiction_count": a.get("contradiction_count"),
                "full_verifier_status": a.get("full_verifier_status"),
            } for a in rejected]
            claim_items.append(_claim(
                "j-alternatives-rejected",
                f"Recorded non-selected alternatives with their verification/evidence "
                f"counts: {desc}.",
                "recorded_verification_results",
                [n for a in desc for n in [
                    decision_id,
                    *[str(x) for x in (a.get("candidate_id"),) if x is not None]]]))
        else:
            claim_items.append(_claim(
                "j-alternatives-rejected-empty",
                "No non-selected evaluated alternatives were recorded.",
                "recorded_alternatives_empty", [decision_id]))
    elif kind == "remaining_uncertainty":
        claim_items.append(_claim(
            "j-remaining-uncertainty",
            f"Recorded remaining uncertainty/evidence need: {uncertainty}.",
            "recorded_uncertainty", [decision_id]))
    elif kind == "what_would_reconsider":
        claim_items.append(_claim(
            "j-reconsideration-conditions",
            f"Recorded generic reconsideration conditions: {reconsider}.",
            "recorded_policy_and_uncertainty", [decision_id]))
    elif kind == "hrl_participation":
        claim_items.append(_claim(
            "j-hrl-participation",
            f"Recorded HRL/Frontier participation: status={hrl.get('status')}, "
            f"called={hrl.get('called')}, calls_delta={hrl.get('calls_delta')}, "
            f"selection_used={hrl.get('selection_used_for_outcome')}, "
            f"causal_status={hrl.get('causal_status')}. HRL is not labelled "
            "causally decisive without intervention evidence.",
            "recorded_hrl_trace", [decision_id] +
            ([str(hrl.get("selection_ref"))] if hrl.get("selection_ref") else [])))
    elif kind == "mechanism_final":
        claim_items.append(_claim(
            "j-mechanism-final",
            f"Recorded final-outcome mechanism: {basis.get('final_outcome_mechanism')}. "
            f"Deterministic policy participated={policy.get('participated')}; "
            f"HRL selection used={hrl.get('selection_used_for_outcome')}.",
            "recorded_mechanism_attribution",
            [decision_id] + ([str(policy.get("policy_id"))]
                             if policy.get("policy_id") else [])))

    # If required fields missing, add explicit missing-provenance claim (no fabrication).
    if missing_req:
        claim_items.append(_claim(
            "j-insufficient-provenance",
            "Required provenance is missing for: " + ", ".join(missing_req) +
            ". No complete justification is fabricated.",
            "missing_provenance", [f"missing:{x}" for x in missing_req],
            traceable=False, status="MISSING_PROVENANCE"))

    # References for original decision vs later intervention/reassessment.
    causal_interventions = [x for x in interventions
                            if x.get("original_decision_id") == decision_id or
                            x.get("decision_id") == decision_id]
    causal_decisive = sorted({
        str(x.get("evidence_id")) for x in causal_interventions
        if x.get("decision_changed") and x.get("evidence_id")
    })
    provenance_categories = copy.deepcopy(record.get("provenance_categories") or {
        "available_at_decision_time": [],
        "examined_by_learner": [],
        "used_by_decision_mechanism": [],
        "causally_decisive_by_intervention": [],
        "causal_role_unknown_or_not_established": [],
        "causal_status": "NOT_LABELLED_DECISIVE_WITHOUT_INTERVENTION",
    })
    if causal_decisive:
        existing = set(provenance_categories.get("causally_decisive_by_intervention") or [])
        existing.update(causal_decisive)
        provenance_categories["causally_decisive_by_intervention"] = sorted(existing)
        provenance_categories["causal_status"] = "INTERVENTION_ESTABLISHED"
        unknown = provenance_categories.get("causal_role_unknown_or_not_established") or []
        provenance_categories["causal_role_unknown_or_not_established"] = [
            x for x in unknown if str(x) not in existing
        ]
    reassessment = None
    if later_reassessment:
        reassessment = build_reassessment_summary(
            record, interventions, provenance_origin=provenance_origin)
    justification = {
        "justification_version": JUSTIFICATION_SCHEMA_VERSION,
        "decision_id": decision_id,
        "decision": outcome,
        "previous_commitment": copy.deepcopy(prior),
        "current_commitment": copy.deepcopy(current),
        "supporting_evidence": supporting,
        "contradictory_evidence": contradictory,
        "excluded_evidence": excluded,
        "evaluated_alternatives": alternatives,
        "verification_results": verification,
        "executed_cognitive_operations": operations,
        "decision_mechanisms": mechanisms,
        "hrl_participation": copy.deepcopy(hrl),
        "decision_basis": {
            "requested_kind": kind,
            "summary": basis.get("summary") or policy.get("outcome_mapping_reason"),
            "final_outcome_mechanism": basis.get("final_outcome_mechanism"),
            "claims": claim_items,
            "all_claims_traceable": all(c.get("traceable") for c in claim_items
                                        if c.get("status") != "MISSING_PROVENANCE"),
            "causally_decisive_evidence_by_intervention": causal_decisive,
            "causal_status": ("INTERVENTION_ESTABLISHED" if causal_decisive
                              else "UNKNOWN_PENDING_INTERVENTION"),
        },
        "remaining_uncertainty": uncertainty,
        "reconsideration_conditions": reconsider,
        "provenance_references": copy.deepcopy(refs),
        "provenance_categories": provenance_categories,
        "justification_status": status,
        "completeness": {
            "status": status,
            "missing_required": missing_req,
            "missing_optional": missing_opt,
            "notes": notes,
        },
        "justification_origin": {
            "original_decision_provenance": True,
            "later_reassessment": bool(later_reassessment),
            "new_reasoning_performed": False,
            "cold_reload_persisted_provenance": provenance_origin,
            "separate_later_interventions_available": bool(causal_interventions),
        },
        "request": {"kind": kind},
    }
    if reassessment is not None:
        justification["later_reassessment"] = reassessment
    return justification


def build_reassessment_summary(record, interventions=None,
                               provenance_origin="PERSISTED_OR_LIVE_RECORD"):
    """Describe later intervention/reassessment separately from original decision."""
    interventions = list(interventions or [])
    if record is None:
        return {
            "reassessment_version": REASSESSMENT_SCHEMA_VERSION,
            "original_decision_id": None,
            "original_provenance_available": False,
            "reassessment_status": "UNAVAILABLE_ORIGINAL_PROVENANCE",
            "later_interventions_considered": [],
            "new_reasoning_performed": False,
            "original_decision_justification_replaced": False,
            "cold_reload_persisted_provenance": provenance_origin,
            "claims": [],
        }
    changed = [x for x in interventions if x.get("decision_changed")]
    unchanged = [x for x in interventions if not x.get("decision_changed")]
    status = ("LATER_INTERVENTION_CHANGED_DECISION" if changed else
              "LATER_INTERVENTION_DID_NOT_CHANGE_RECORDED_OUTCOME" if interventions else
              "NO_LATER_INTERVENTION_RECORDED")
    claims = []
    if changed:
        claims.append(_claim(
            "j-later-changed",
            f"{len(changed)} isolated later intervention(s) changed the recorded "
            "decision outcome; this is a separate reassessment, not the original "
            "decision-time justification.",
            "later_intervention_result",
            [str(x.get("intervention_id") or x.get("original_decision_id") or
                 record.get("decision_id")) for x in changed],
            traceable=True))
    elif unchanged:
        claims.append(_claim(
            "j-later-unchanged",
            f"{len(unchanged)} isolated later intervention(s) did not change the "
            "recorded decision outcome; original decision justification remains "
            "separate from this null reassessment result.",
            "later_intervention_result",
            [str(x.get("intervention_id") or x.get("original_decision_id") or
                 record.get("decision_id")) for x in unchanged],
            traceable=True))
    else:
        claims.append(_claim(
            "j-no-later-intervention",
            "No later isolated intervention/reassessment is recorded for this "
            "decision.",
            "recorded_interventions_empty",
            [str(record.get("decision_id"))], traceable=True))
    return {
        "reassessment_version": REASSESSMENT_SCHEMA_VERSION,
        "original_decision_id": record.get("decision_id"),
        "original_provenance_available": True,
        "reassessment_status": status,
        "later_interventions_considered": copy.deepcopy(interventions),
        "new_reasoning_performed": False,
        "original_decision_justification_replaced": False,
        "cold_reload_persisted_provenance": provenance_origin,
        "claims": claims,
    }


def build_reassessment_justification(store, decision_id,
                                     interventions=None,
                                     provenance_origin="PERSISTED_OR_LIVE_RECORD"):
    """Return a separate later-reassessment representation for a prior decision."""
    record = store.get_record(decision_id) if store is not None else None
    if interventions is None and store is not None:
        interventions = store.interventions_for(decision_id)
    summary = build_reassessment_summary(
        record, interventions or [], provenance_origin=provenance_origin)
    return {
        "reassessment_version": REASSESSMENT_SCHEMA_VERSION,
        "reassessment_of_decision_id": str(decision_id),
        "original_decision_justification_preserved_separately": True,
        "original_justification_status": compute_justification_status(record)[0],
        "original_provenance_references": (
            copy.deepcopy(record.get("provenance_references") or {})
            if record is not None else None),
        "reassessment": summary,
        "new_reasoning_performed": False,
    }


def validate_justification(justification):
    """Lightweight structural validator for the structured justification output."""
    errors = []
    if not isinstance(justification, dict):
        return ["justification_not_object"]
    for key in JUSTIFICATION_REQUIRED_FIELDS:
        if key not in justification:
            errors.append(f"missing:{key}")
    if justification.get("justification_version") != JUSTIFICATION_SCHEMA_VERSION:
        errors.append("justification_version_mismatch")
    if justification.get("justification_status") not in JUSTIFICATION_STATUSES:
        errors.append("invalid_justification_status")
    completeness = justification.get("completeness") or {}
    if completeness.get("status") not in JUSTIFICATION_STATUSES:
        errors.append("invalid_completeness_status")
    basis = justification.get("decision_basis") or {}
    claims = basis.get("claims")
    if not isinstance(claims, list) or not claims:
        errors.append("decision_basis_claims_required")
    else:
        for index, claim in enumerate(claims):
            if not isinstance(claim, dict):
                errors.append(f"claim_not_object:{index}")
                continue
            for key in ("claim_id", "claim", "basis_type", "references",
                        "traceable", "status", "origin"):
                if key not in claim:
                    errors.append(f"claim_{index}_missing:{key}")
    return errors


def validate_provenance_record(record):
    """Lightweight structural validator (JSON schema files are also provided)."""
    errors = []
    if not isinstance(record, dict):
        return ["record_not_object"]
    for key in ("schema_version", "decision_id", "selected_outcome",
                "provenance_references"):
        if key not in record or record.get(key) in (None, ""):
            errors.append(f"missing:{key}")
    if record.get("schema_version") != PROVENANCE_SCHEMA_VERSION:
        errors.append("schema_version_mismatch")
    if record.get("selected_outcome") not in (
            "RETAIN", "RETRACT", "REVISE", "ABSTAIN", "REQUEST_EVIDENCE"):
        errors.append("invalid_selected_outcome")
    for key in ("observations_available", "evidence_considered",
                "excluded_evidence", "conflicts_detected",
                "hypotheses_generated", "evaluated_alternatives",
                "verification_results", "executed_cognitive_operations",
                "decision_mechanisms"):
        if key not in record or not isinstance(record.get(key), list):
            errors.append(f"list_required:{key}")
    return errors