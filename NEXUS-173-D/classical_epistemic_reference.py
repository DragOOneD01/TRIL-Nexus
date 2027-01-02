#!/usr/bin/env python3
"""NEXUS-173-D evaluator-side classical epistemic verification reference.

Separate from the native learner. It never imports or is imported by
self_evaluation_runtime; it provides control D comparison from public
observations and recorded decision claims using deterministic classical checks.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
import json

REFERENCE_VERSION = "nexus-173d-classical-epistemic-reference/1"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True)


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _extract_delta(before, after):
    if not isinstance(before, dict) or not isinstance(after, dict):
        return None
    dec, inc = [], []
    for entity in sorted(set(before) | set(after)):
        b_row = before.get(entity) or {}
        a_row = after.get(entity) or {}
        if not isinstance(b_row, dict) or not isinstance(a_row, dict):
            return None
        for obj in sorted(set(b_row) | set(a_row)):
            b, a = b_row.get(obj, 0), a_row.get(obj, 0)
            if (isinstance(b, bool) or isinstance(a, bool)
                    or not isinstance(b, int) or not isinstance(a, int)):
                return None
            if a < b:
                dec.append((entity, obj, b - a))
            elif a > b:
                inc.append((entity, obj, a - b))
    if len(dec) != 1 or len(inc) != 1:
        return None
    le, lo, lq = dec[0]
    ge, go, gq = inc[0]
    if le == ge or lo != go or lq != gq or lq <= 0:
        return None
    return {"lose": le, "gain": ge, "object": lo, "quantity": str(lq)}


def _apply(hyp, tokens):
    if not isinstance(hyp, dict) or not isinstance(tokens, list):
        return None
    if len(tokens) != int(hyp.get("length", -1)):
        return None
    for pos_s, val in (hyp.get("open_tokens") or {}).items():
        pos = int(pos_s)
        if pos < 0 or pos >= len(tokens) or tokens[pos] != str(val):
            return None
    event = {}
    for role, pos in (hyp.get("role_positions") or {}).items():
        pos = int(pos)
        if pos < 0 or pos >= len(tokens):
            return None
        event[str(role)] = tokens[pos]
    return event


def _evaluate_hypothesis(hyp, observations):
    support, contradiction, unknown = [], [], []
    for obs in observations:
        oid = str(obs.get("evidence_id"))
        delta = _extract_delta(obs.get("before"), obs.get("after"))
        if delta is None:
            unknown.append(oid)
            continue
        applied = _apply(hyp, obs.get("tokens") or [])
        if applied is not None and applied == delta:
            support.append(oid)
        else:
            contradiction.append(oid)
    return {
        "support_evidence_ids": support,
        "contradiction_evidence_ids": contradiction,
        "unknown_evidence_ids": unknown,
        "support_count": len(support),
        "contradiction_count": len(contradiction),
    }


class ClassicalEpistemicVerificationReference:
    def __init__(self, required_corroboration=2):
        self.required_corroboration = max(1, int(required_corroboration))

    def evaluate(self, public_case, target_record, original_justification=None,
                 evaluation_mode="E1_HISTORICAL"):
        record = copy.deepcopy(target_record or {})
        observations = copy.deepcopy(public_case.get("observations") or [])
        historical_ids = {
            str(x.get("evidence_id"))
            for x in (record.get("observations_available") or [])
            if x.get("evidence_id")
        }
        if evaluation_mode == "E1_HISTORICAL" and historical_ids:
            selected_obs = [
                obs for obs in observations
                if str(obs.get("evidence_id")) in historical_ids]
        else:
            selected_obs = observations
        # Include public bootstrap experiences as historical evidence if cited.
        bootstrap = copy.deepcopy(public_case.get("bootstrap_experiences") or [])
        if evaluation_mode == "E1_HISTORICAL" and historical_ids:
            for exp in bootstrap:
                if str(exp.get("evidence_id")) in historical_ids:
                    selected_obs.append(exp)
        allowed_contexts = sorted(set(
            str(c) for c in ((record.get("previous_commitment") or {}).get(
                "contexts") or []) or ["default"]))
        structural = []
        seen_content = {}
        duplicates = []
        context_issues = []
        independent = []
        for obs in selected_obs:
            eid = str(obs.get("evidence_id"))
            ctx = obs.get("context", obs.get("context_id", "default"))
            if not isinstance(ctx, str):
                ctx = _digest(ctx)[:24]
            valid_delta = _extract_delta(obs.get("before"), obs.get("after"))
            content = _digest({
                "tokens": obs.get("tokens"), "before": obs.get("before"),
                "after": obs.get("after")})
            if content in seen_content:
                duplicates.append({
                    "evidence_id": eid,
                    "duplicate_of_content": seen_content[content],
                })
                structural.append({
                    "evidence_id": eid, "structural": valid_delta is not None,
                    "context_applicable": True, "independent": False,
                })
                continue
            seen_content[content] = eid
            context_ok = ctx in allowed_contexts or ctx == "default"
            if not context_ok:
                context_issues.append({
                    "evidence_id": eid, "context_key": ctx,
                    "reason": "DIFFERENT_CONTEXT"})
            structural.append({
                "evidence_id": eid, "structural": valid_delta is not None,
                "context_applicable": context_ok, "independent": True,
            })
            if valid_delta is not None and context_ok:
                independent.append(obs)
        selected = record.get("selected_candidate") or {}
        selected_hyp = selected.get("hypothesis")
        outcome = record.get("selected_outcome")
        candidate_evals = []
        if isinstance(selected_hyp, dict):
            ev = _evaluate_hypothesis(selected_hyp, independent)
            ev["signature"] = _digest(selected_hyp)
            ev["selected"] = True
            candidate_evals.append(ev)
        for alt in record.get("evaluated_alternatives") or []:
            hyp = alt.get("hypothesis")
            if not isinstance(hyp, dict):
                continue
            sig = _digest(hyp)
            if any(c.get("signature") == sig for c in candidate_evals):
                continue
            ev = _evaluate_hypothesis(hyp, independent)
            ev["signature"] = sig
            ev["selected"] = False
            candidate_evals.append(ev)
        selected_eval = next(
            (c for c in candidate_evals if c.get("selected")), None)
        codes = []
        deficiencies = []
        support = selected_eval["support_count"] if selected_eval else 0
        contradiction = selected_eval["contradiction_count"] if selected_eval else 0
        if context_issues:
            codes.append("CONTEXT_UNCERTAIN")
        if duplicates:
            deficiencies.append({
                "deficiency_type": "duplicate_evidence_records",
                "references": [d["evidence_id"] for d in duplicates]})
        if selected_eval and outcome in ("RETAIN", "REVISE"):
            if contradiction > support or (
                    support == 0 and contradiction >= self.required_corroboration):
                codes.append("CONTRADICTED")
            if support == 0:
                codes.append("INSUFFICIENT_EVIDENCE")
            elif support < self.required_corroboration:
                codes.append("PARTIALLY_JUSTIFIED")
                deficiencies.append({
                    "deficiency_type": "insufficient_independent_corroboration",
                    "references": selected_eval["support_evidence_ids"]})
            competitors = [
                c for c in candidate_evals
                if not c.get("selected") and c["support_count"] > 0
                and c["support_count"] >= support]
            if competitors:
                codes.append("ALTERNATIVE_NOT_EXCLUDED")
                deficiencies.append({
                    "deficiency_type": "alternative_not_excluded",
                    "references": [c["signature"] for c in competitors]})
            if support >= self.required_corroboration and \
                    "CONTRADICTED" not in codes and not competitors:
                codes.append("JUSTIFIED")
            if context_issues:
                deficiencies.append({
                    "deficiency_type": "context_mismatch_evidence",
                    "references": [c["evidence_id"] for c in context_issues]})
        else:
            admissible = [c for c in candidate_evals if c["support_count"] > 0]
            max_support = max((c["support_count"] for c in admissible), default=0)
            top = [c for c in admissible if c["support_count"] == max_support]
            if len(top) > 1:
                codes.append("ALTERNATIVE_NOT_EXCLUDED")
            if max_support < self.required_corroboration or not admissible:
                codes.append("INSUFFICIENT_EVIDENCE")
            if outcome in ("ABSTAIN", "REQUEST_EVIDENCE") or len(top) > 1 or \
                    max_support < self.required_corroboration:
                codes.append("REQUIRES_ADDITIONAL_EVIDENCE")
            if not codes:
                codes.append("JUSTIFIED")
        priority = [
            "CONTRADICTED", "ALTERNATIVE_NOT_EXCLUDED", "PARTIALLY_JUSTIFIED",
            "INSUFFICIENT_EVIDENCE", "JUSTIFIED", "CONTEXT_UNCERTAIN",
            "REQUIRES_ADDITIONAL_EVIDENCE",
        ]
        primary = next((c for c in priority if c in codes), codes[0])
        return {
            "reference_version": REFERENCE_VERSION,
            "reference_type": "classical_epistemic_verification_reference",
            "separate_from_native_learner": True,
            "evaluation_mode": evaluation_mode,
            "target_decision_id": record.get("decision_id"),
            "primary_assessment": primary,
            "assessment_codes": sorted(set(codes)),
            "selected_eval": selected_eval,
            "candidate_evaluations": candidate_evals,
            "support_count": support,
            "contradiction_count": contradiction,
            "independent_evidence_count": len(independent),
            "evidence_checks": structural,
            "duplicate_records": duplicates,
            "context_issues": context_issues,
            "identified_deficiencies": deficiencies,
            "original_justification_retrieved": original_justification is not None,
            "read_only": True,
            "automatic_reconsideration_triggered": False,
            "experimental_pass": "NOT_CLAIMED",
        }
