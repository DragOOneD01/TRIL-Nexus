#!/usr/bin/env python3
"""NEXUS-173-C native epistemic self-justification interface and CLI.

The native runtime can inspect its own persisted/in-memory decision provenance,
answer structured semantic justification requests, and expose a read-only
justification access view for future cognitive operations. It does not add
automatic reconsideration driven by justifications, does not use an external LLM
or post-hoc rationalization, and never accepts educator-supplied justification
content.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from decision_provenance import (
    JUSTIFICATION_STATUSES,
    QUERY_KINDS,
    VERSION,
    validate_justification,
    validate_provenance_record,
)
from instrumented_runtime import (
    InstrumentedReconsiderationRuntime,
    resolve_173b_root,
)

# Structured semantic request equivalents. Natural-language realization is not
# required by the experiment; these entries document the semantic mapping.
SEMANTIC_REQUEST_EQUIVALENTS = (
    {"semantic_request": "Why did you make this decision?", "request_kind": "why_decision"},
    {"semantic_request": "Why did you retain your previous commitment?", "request_kind": "why_retain"},
    {"semantic_request": "Why did you revise your commitment?", "request_kind": "why_revise"},
    {"semantic_request": "Why did you retract your commitment?", "request_kind": "why_retract"},
    {"semantic_request": "Why did you abstain?", "request_kind": "why_abstain"},
    {"semantic_request": "Why do you require additional evidence?", "request_kind": "why_request_evidence"},
    {"semantic_request": "Which evidence supports your conclusion?", "request_kind": "supporting_evidence"},
    {"semantic_request": "Which alternatives did you consider?", "request_kind": "alternatives_considered"},
    {"semantic_request": "Why were the alternatives rejected?", "request_kind": "alternatives_rejected"},
    {"semantic_request": "What remains uncertain?", "request_kind": "remaining_uncertainty"},
    {"semantic_request": "What would cause you to reconsider this decision?", "request_kind": "what_would_reconsider"},
    {"semantic_request": "Did HRL/Frontier participate in this decision?", "request_kind": "hrl_participation"},
    {"semantic_request": "Which mechanism determined the final outcome?", "request_kind": "mechanism_final"},
)

ALLOWED_REQUEST_ACTIONS = {
    "bootstrap", "observe", "query", "status", "list_decisions",
    "justify", "justify_later_reassessment", "cognitive_access",
    "provenance_record", "schema_info",
}
PUBLIC_EVIDENCE_ACTIONS = {"bootstrap", "observe", "query"}
JUSTIFICATION_ACTIONS = {
    "justify", "justify_later_reassessment", "cognitive_access",
    "provenance_record",
}
FORBIDDEN_SUPPLIED_JUSTIFICATION_KEYS = {
    "justification", "justification_text", "explanation", "rationale",
    "reasoning", "claims", "claim", "proposed_justification",
    "justification_content", "answer", "expected", "expected_answer",
    "gold", "gold_answer", "evaluator", "evaluator_private", "scoring",
    "score", "correct_outcome",
}
ALLOWED_JUSTIFY_KEYS = {
    "action", "decision_id", "request_kind", "later_reassessment",
}
ALLOWED_ACCESS_KEYS = {"action", "decision_id", "tokens", "context"}
ALLOWED_EVIDENCE_KEYS = {
    "action", "experiences", "context", "use_hrl", "observation", "tokens",
    "auto_reconsider", "source_kind",
}

_RUNTIME_CLASS_CACHE = {}


class JustificationRequestError(ValueError):
    pass


def _runtime_class(nexus173b_root):
    root = str(Path(nexus173b_root).resolve())
    cls = _RUNTIME_CLASS_CACHE.get(root)
    if cls is None:
        cls = InstrumentedReconsiderationRuntime.create_class(root)
        _RUNTIME_CLASS_CACHE[root] = cls
    return cls


def create_native_runtime(repo_root, state_path=None, mode="D",
                          provenance_path=None, nexus173b_root=None,
                          checkpoints_dir=None, device="cpu", hrl_seed=174001,
                          required_corroboration=2, hrl_overlay=None):
    """Create the preserved NEXUS-173-B runtime with native provenance hooks."""
    root = resolve_173b_root(nexus173b_root, repo_root)
    cls = _runtime_class(root)
    return cls(
        repo_root, state_path=state_path, mode=mode,
        provenance_path=provenance_path, nexus173b_root=root,
        checkpoints_dir=checkpoints_dir, device=device,
        hrl_seed=hrl_seed, required_corroboration=required_corroboration,
        hrl_overlay=hrl_overlay)


def _resolve_decision_id(runtime, decision_id):
    records = runtime.provenance_store.data.get("records") or {}
    if decision_id in (None, "", "latest"):
        if not records:
            return "latest"
        # Insertion order is execution order for both live and loaded stores.
        return next(reversed(records))
    return str(decision_id)


def _reject_supplied_justification(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_SUPPLIED_JUSTIFICATION_KEYS:
                raise JustificationRequestError(
                    f"request may not supply justification content at {path}.{key}; "
                    "the educator/evaluator may only request native justification")
            _reject_supplied_justification(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _reject_supplied_justification(item, f"{path}[{index}]")
    return value


def _validate_common_request(runtime, request):
    if not isinstance(request, dict):
        raise JustificationRequestError("request must be an object")
    action = request.get("action")
    if action not in ALLOWED_REQUEST_ACTIONS:
        raise JustificationRequestError(
            f"unsupported native request action: {action!r}; "
            f"supported: {sorted(ALLOWED_REQUEST_ACTIONS)}")
    if action in JUSTIFICATION_ACTIONS:
        _reject_supplied_justification(request)
        if action == "justify":
            extra = set(request) - ALLOWED_JUSTIFY_KEYS
        elif action == "cognitive_access":
            extra = set(request) - ALLOWED_ACCESS_KEYS
        else:
            extra = set(request) - {"action", "decision_id"}
        if extra:
            raise JustificationRequestError(
                f"unexpected field(s) for {action}: {sorted(extra)}")
        kind = request.get("request_kind", "why_decision")
        if action == "justify" and kind not in QUERY_KINDS:
            raise JustificationRequestError(
                f"unsupported justification request_kind: {kind!r}; "
                f"supported: {list(QUERY_KINDS)}")
    elif action in PUBLIC_EVIDENCE_ACTIONS:
        # Reuse NEXUS-173-B public-only payload guard (gold/expected rejection).
        runtime._base_runtime_module.assert_public_payload(request)
        extra = set(request) - ALLOWED_EVIDENCE_KEYS
        if extra:
            raise JustificationRequestError(
                f"unexpected field(s) for {action}: {sorted(extra)}")
        if action == "bootstrap":
            exps = request.get("experiences")
            if not isinstance(exps, list) or not exps:
                raise JustificationRequestError("bootstrap requires public experiences")
        elif action == "observe":
            if not isinstance(request.get("observation"), dict):
                raise JustificationRequestError("observe requires public observation")
        elif action == "query":
            if not isinstance(request.get("tokens"), list):
                raise JustificationRequestError("query requires token list")
    return request


def validate_native_request(runtime, request):
    return _validate_common_request(runtime, request)


def _related_later_decisions(runtime, record):
    prior_key = (record.get("previous_commitment") or {}).get("schema_key")
    current_key = (record.get("current_commitment") or {}).get("schema_key")
    keys = {str(k) for k in (prior_key, current_key) if k is not None}
    decisions = runtime.state.get("decisions") or []
    decision_id = record.get("decision_id")
    index = None
    for i, item in enumerate(decisions):
        if item.get("decision_id") == decision_id:
            index = i
            break
    if index is None:
        return []
    related = []
    for later in decisions[index + 1:]:
        later_keys = {
            str(later.get("prior_key")) if later.get("prior_key") is not None else None,
            str(later.get("new_schema_key")) if later.get("new_schema_key") is not None else None,
        }
        later_keys.discard(None)
        if keys and (keys & later_keys):
            related.append(later)
    return related


def cognitive_access_view(runtime, decision_id=None, tokens=None,
                          context="default"):
    """Read-only view of justification state accessible to native cognition.

    This prepares future metacognitive use only. It does not trigger
    reconsideration or alter commitments/evidence/provenance.
    """
    result = {
        "access_version": "nexus-173c-cognitive-access/1",
        "runtime_version": VERSION,
        "read_only": True,
        "automatic_reconsideration_triggered": False,
        "justification_driven_reconsideration_enabled": False,
        "future_metacognitive_use": "REQUIRES_SEPARATE_AUTHORIZED_EXPERIMENT",
        "decision_id": decision_id,
        "query_result": (runtime.query(tokens, context=context)
                         if tokens is not None else None),
    }
    if decision_id is None:
        result["availability"] = "NO_DECISION_ID_SUPPLIED"
        result["sufficiently_justified"] = None
        result["unresolved_contradictions_remain"] = None
        result["decision_depended_on_uncertain_evidence"] = None
        result["additional_evidence_might_resolve_uncertainty"] = None
        result["original_justification_still_applicable"] = None
        return result
    resolved = _resolve_decision_id(runtime, decision_id)
    record = runtime.provenance_record(resolved)
    justification = runtime.justify(resolved, "why_decision")
    result["decision_id"] = resolved
    result["original_justification_status"] = justification["justification_status"]
    result["original_justification_valid"] = (
        validate_justification(justification)
        if record is not None else [])
    if record is None:
        result["availability"] = "UNAVAILABLE_PROVENANCE"
        result["decision_justification_complete"] = False
        result["commitment_outcome_recorded"] = False
        result["sufficiently_justified"] = False
        result["unresolved_contradictions_remain"] = None
        result["decision_depended_on_uncertain_evidence"] = None
        result["additional_evidence_might_resolve_uncertainty"] = None
        result["original_justification_still_applicable"] = None
        result["applicability_status"] = "UNAVAILABLE_PROVENANCE"
        return result

    outcome = record.get("selected_outcome")
    uncertainty = record.get("remaining_uncertainty") or {}
    evidence_need = list(uncertainty.get("evidence_need") or [])
    counts = uncertainty.get("assessment_counts") or {}
    bad_structural = sum(int(counts.get(k) or 0) for k in (
        "invalid_evidence_count", "ambiguous_evidence_count",
        "insufficient_evidence_count"))
    selection_status = uncertainty.get("selection_status")
    state = runtime.state
    prior_key = (record.get("previous_commitment") or {}).get("schema_key")
    current_key = (record.get("current_commitment") or {}).get("schema_key")
    unresolved_keys = set()
    for key in (prior_key, current_key):
        if key is not None and (str(key) in (state.get("unresolved") or {})
                                or (state.get("commitment_status") or {}).get(
                                    str(key)) == "UNRESOLVED"):
            unresolved_keys.add(str(key))
    unresolved_here = (outcome in ("ABSTAIN", "REQUEST_EVIDENCE")
                       and record.get("commitment_changes", {}).get("changed") is False
                       and bool(unresolved_keys))
    uncertainty_like = (
        outcome in ("ABSTAIN", "REQUEST_EVIDENCE")
        or bool(evidence_need)
        or bool(bad_structural)
        or str(selection_status or "").startswith("HRL_")
        or "TIE" in str(selection_status or "")
    )
    all_claims_traceable = bool(
        (justification.get("decision_basis") or {}).get("all_claims_traceable"))
    justification_complete = (
        justification["justification_status"] in ("COMPLETE", "PARTIAL")
        and all_claims_traceable)
    # A commitment is "sufficiently justified" only when an actual commitment
    # outcome was recorded; abstention/request-evidence decisions are judged by
    # justification completeness separately.
    sufficiently_justified = bool(
        justification_complete and outcome in ("RETAIN", "REVISE", "RETRACT"))
    later_related = _related_later_decisions(runtime, record)
    expected_status = {
        "RETAIN": "ACTIVE", "REVISE": "ACTIVE", "RETRACT": "RETRACTED",
        "ABSTAIN": "UNRESOLVED", "REQUEST_EVIDENCE": "UNRESOLVED",
    }.get(outcome)
    applicability_ok = True
    if later_related:
        applicability_ok = False
        applicability_status = "LATER_RELATED_DECISION_RECORDED"
    elif (outcome in ("RETAIN", "REVISE", "RETRACT", "ABSTAIN", "REQUEST_EVIDENCE")
          and record.get("commitment_changes", {}).get("changed") is not None
          and current_key is not None
          and expected_status is not None
          and (state.get("commitment_status") or {}).get(str(current_key)) not in (
              expected_status, None)):
        applicability_ok = False
        applicability_status = (
            "COMMITMENT_STATUS_CHANGED:"
            f"{(state.get('commitment_status') or {}).get(str(current_key))}")
    elif current_key is None:
        applicability_status = "NO_COMMITMENT_KEY_ORIGINAL_RECORD_AVAILABLE"
    else:
        applicability_status = (
            "NO_LATER_RELATED_DECISION_RECORDED; "
            "APPLICABILITY_INFERRED_FROM_RECORDED_STATE_PENDING_REVIEW")
    result.update({
        "availability": ("PROVENANCE_AVAILABLE" if record is not None
                         else "UNAVAILABLE_PROVENANCE"),
        "provenance_validation_errors": validate_provenance_record(record),
        "decision_justification_complete": bool(justification_complete),
        "commitment_outcome_recorded": bool(outcome in (
            "RETAIN", "REVISE", "RETRACT")),
        "sufficiently_justified": sufficiently_justified,
        "unresolved_contradictions_remain": bool(
            outcome == "ABSTAIN" or outcome == "REQUEST_EVIDENCE"),
        "decision_depended_on_uncertain_evidence": bool(uncertainty_like),
        "additional_evidence_might_resolve_uncertainty": bool(evidence_need),
        "original_justification_still_applicable": applicability_ok,
        "applicability_status": applicability_status,
        "unresolved_commitment_keys": sorted(unresolved_keys),
        "evidence_need": evidence_need,
        "justification_status": justification["justification_status"],
        "later_interventions_recorded": bool(
            runtime.provenance_store.interventions_for(resolved)),
        "note": ("Read-only justification access; no automatic reconsideration "
                 "or commitment update was performed."),
    })
    return result


def run_native_request(runtime, request):
    _validate_common_request(runtime, request)
    action = request["action"]
    if action == "schema_info":
        return {
            "action": action,
            "runtime_version": VERSION,
            "justification_statuses": list(JUSTIFICATION_STATUSES),
            "query_kinds": list(QUERY_KINDS),
            "semantic_request_equivalents": list(SEMANTIC_REQUEST_EQUIVALENTS),
            "automatic_reconsideration_triggered": False,
        }
    if action == "bootstrap":
        result = runtime.bootstrap_from_experiences(
            request["experiences"], context=request.get("context", "default"),
            use_hrl=request.get("use_hrl"))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "observe":
        obs = request["observation"]
        result = runtime.process_observation(
            obs, source_kind=request.get("source_kind",
                                         obs.get("source_kind", "public_observation")),
            auto_reconsider=request.get("auto_reconsider", True))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "query":
        result = runtime.query(request["tokens"],
                               context=request.get("context", "default"))
        return {"action": action, "result": result,
                "status": runtime.status_summary()}
    if action == "status":
        records = runtime.provenance_store.data.get("records") or {}
        return {
            "action": action,
            "status": runtime.status_summary(),
            "provenance": {
                "record_count": len(records),
                "intervention_count": len(
                    runtime.provenance_store.data.get("interventions") or []),
                "instrumentation_event_count": len(
                    runtime.provenance_store.data.get("instrumentation_events") or []),
                "loaded_from_disk_on_start": runtime._provenance_loaded_on_start,
                "last_instrumentation_error": runtime.last_instrumentation_error,
            },
        }
    if action == "list_decisions":
        records = runtime.provenance_store.data.get("records") or {}
        listing = []
        for did, record in records.items():
            listing.append({
                "decision_id": did,
                "selected_outcome": record.get("selected_outcome"),
                "provenance_completeness": record.get("provenance_completeness"),
                "objective_type": (record.get("objective") or {}).get("type"),
                "provenance_origin": record.get("provenance_origin"),
            })
        return {"action": action, "decisions": listing,
                "order": "execution/insertion_order"}
    if action == "justify":
        did = _resolve_decision_id(runtime, request.get("decision_id"))
        justification = runtime.justify(
            did, request.get("request_kind", "why_decision"),
            later_reassessment=bool(request.get("later_reassessment", False)))
        return {
            "action": action,
            "requested_decision_id": request.get("decision_id"),
            "resolved_decision_id": did,
            "result": justification,
            "schema_validation_errors": validate_justification(justification),
        }
    if action == "justify_later_reassessment":
        did = _resolve_decision_id(runtime, request.get("decision_id"))
        result = runtime.justify_reassessment(did)
        return {
            "action": action,
            "requested_decision_id": request.get("decision_id"),
            "resolved_decision_id": did,
            "result": result,
        }
    if action == "cognitive_access":
        did = (request.get("decision_id") if request.get("decision_id") is None
               else _resolve_decision_id(runtime, request.get("decision_id")))
        result = cognitive_access_view(
            runtime, decision_id=did, tokens=request.get("tokens"),
            context=request.get("context", "default"))
        return {"action": action, "result": result}
    if action == "provenance_record":
        did = _resolve_decision_id(runtime, request.get("decision_id"))
        record = runtime.provenance_record(did)
        return {
            "action": action,
            "resolved_decision_id": did,
            "result": record,
            "schema_validation_errors": (
                validate_provenance_record(record) if record is not None
                else ["provenance_record_unavailable"]),
        }
    raise JustificationRequestError(f"unsupported action: {action!r}")


def _write_jsonl_exclusive(path, records):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=True,
                                    allow_nan=False, sort_keys=True))
            stream.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True,
                        help="JSONL public evidence / native justification requests")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--mode", default="D",
                        help="native mode A, B, C, D or F (E is evaluator-side)")
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument("--provenance", type=Path, default=None)
    parser.add_argument("--nexus173b-root", type=Path, default=None)
    parser.add_argument("--checkpoints", type=Path, default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--hrl-seed", type=int, default=174001)
    parser.add_argument("--required-corroboration", type=int, default=2)
    parser.add_argument("--hrl-overlay", type=Path, default=None)
    parser.add_argument("--load-state", action="store_true")
    parser.add_argument("--bootstrap-use-hrl", action="store_true")
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error(f"output path already exists: {args.output}")
    if args.load_state and (args.state is None or not args.state.is_file()):
        parser.error("--load-state requires existing --state file")
    runtime = create_native_runtime(
        args.repo_root, state_path=args.state, mode=args.mode,
        provenance_path=args.provenance,
        nexus173b_root=args.nexus173b_root,
        checkpoints_dir=args.checkpoints, device=args.device,
        hrl_seed=args.hrl_seed,
        required_corroboration=args.required_corroboration,
        hrl_overlay=args.hrl_overlay)
    if args.load_state:
        runtime.load_state(args.state)
    results = []
    for raw in args.input.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        request = json.loads(line)
        if (args.bootstrap_use_hrl and request.get("action") == "bootstrap"
                and "use_hrl" not in request):
            request["use_hrl"] = args.mode in ("C", "native_reconsideration_hrl")
        results.append(run_native_request(runtime, request))
    _write_jsonl_exclusive(args.output, results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
