#!/usr/bin/env python3
"""NEXUS-173-B evaluator-side classical belief-revision / truth-maintenance reference.

This module is intentionally separate from the native learner runtime. It is a
control E reference for joint evaluation; it must never be imported into the
native reconsideration runtime or supplied to the learner as an oracle. It uses
only public evidence/prior commitment fields and deterministic enumeration/
truth-maintenance bookkeeping. No gold/expected decisions are accepted.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
import json

REFERENCE_VERSION = "nexus-173b-classical-tms-reference/1"
FORBIDDEN_KEYS = {
    "gold", "gold_answer", "expected", "expected_event",
    "expected_answer", "desired_decision", "desired_revision_decision",
    "target_role_assignments", "evaluator_private", "score", "scoring",
    "correct_outcome",
}
DEFAULT_ROLES = ("lose", "gain", "object", "quantity")


class ReferenceError(ValueError):
    pass


def _assert_public(value, path="$"):
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in FORBIDDEN_KEYS:
                raise ReferenceError(f"forbidden evaluator/gold field at {path}.{key}")
            _assert_public(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _assert_public(item, f"{path}[{index}]")
    return value


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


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
            if isinstance(b, bool) or isinstance(a, bool) or not isinstance(b, int) or not isinstance(a, int):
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
    if not isinstance(tokens, list) or len(tokens) != int(hyp.get("length", -1)):
        return None
    for pos_s, val in (hyp.get("open_tokens") or {}).items():
        pos = int(pos_s)
        if pos < 0 or pos >= len(tokens) or tokens[pos] != str(val):
            return None
    event = {}
    role_positions = hyp.get("role_positions") or {}
    for role in hyp.get("roles") or DEFAULT_ROLES:
        if role not in role_positions:
            return None
        pos = int(role_positions[role])
        if pos < 0 or pos >= len(tokens):
            return None
        event[role] = tokens[pos]
    return event


def _sig(hyp):
    return _digest({
        "length": int(hyp["length"]),
        "roles": list(hyp.get("roles") or DEFAULT_ROLES),
        "role_positions": {str(k): int(v)
                           for k, v in (hyp.get("role_positions") or {}).items()},
        "open_tokens": {str(k): str(v)
                        for k, v in (hyp.get("open_tokens") or {}).items()},
    })


def _enumerate_for_observation(obs):
    tokens = obs["tokens"]
    delta = _extract_delta(obs["before"], obs["after"])
    if delta is None:
        return []
    length = len(tokens)
    roles = list(DEFAULT_ROLES)
    candidates = {}
    for positions in itertools.permutations(range(length), len(roles)):
        role_positions = {role: pos for role, pos in zip(roles, positions)}
        if any(tokens[pos] != str(delta.get(role)) for role, pos in role_positions.items()):
            continue
        used = set(role_positions.values())
        open_positions = [p for p in range(length) if p not in used]
        hyp = {
            "length": length,
            "roles": roles,
            "role_positions": role_positions,
            "open_positions": open_positions,
            "open_tokens": {str(p): str(tokens[p]) for p in open_positions},
        }
        candidates[_sig(hyp)] = hyp
    return list(candidates.values())


class ClassicalTruthMaintenanceReference:
    """Separate deterministic reference for evaluator control E.

    A truth-maintenance table records each public observation and which
    candidate commitment it supports/contradicts. It does not use HRL/Frontier,
    R12, or any learner runtime. Outcome selection uses maximal independent
    public-evidence support; ties/insufficient evidence yield abstain/request.
    """

    def __init__(self, required_corroboration=2):
        self.required_corroboration = max(1, int(required_corroboration))

    def _context_key(self, obs):
        ctx = obs.get("context", obs.get("context_id", "default"))
        if isinstance(ctx, str):
            return ctx
        if ctx is None:
            return "default"
        return _digest(ctx)[:24]

    def evaluate(self, public_case):
        _assert_public(public_case)
        if not isinstance(public_case, dict):
            raise ReferenceError("public_case must be an object")
        prior = public_case.get("prior_schema")
        observations = public_case.get("observations") or []
        if not isinstance(observations, list):
            raise ReferenceError("observations must be a list")
        if prior is not None:
            if not isinstance(prior, dict):
                raise ReferenceError("prior_schema must be an object")
            prior = copy.deepcopy(prior)
        prior_ctxs = set(public_case.get("prior_contexts") or [])
        candidates = {}
        if prior is not None:
            candidates[_sig(prior)] = {
                "hypothesis": prior, "sources": ["prior_commitment"]
            }
        valid_obs = []
        dispositions = []
        seen = set()
        for obs in observations:
            if not isinstance(obs, dict):
                dispositions.append({"evidence_id": None, "disposition": "INVALID"})
                continue
            eid = obs.get("evidence_id")
            ctx = self._context_key(obs)
            delta = _extract_delta(obs.get("before"), obs.get("after"))
            if delta is None or not isinstance(obs.get("tokens"), list) or not obs.get("tokens"):
                dispositions.append({
                    "evidence_id": eid, "context_key": ctx,
                    "disposition": "INVALID_OR_INSUFFICIENT"})
                continue
            if prior_ctxs and ctx not in prior_ctxs and ctx != "default":
                dispositions.append({
                    "evidence_id": eid, "context_key": ctx,
                    "disposition": "DIFFERENT_CONTEXT"})
                continue
            digest = _digest({"tokens": obs["tokens"], "before": obs["before"],
                              "after": obs["after"], "context": ctx})
            if digest in seen:
                dispositions.append({
                    "evidence_id": eid, "context_key": ctx,
                    "disposition": "DUPLICATE_SUPPRESSED"})
                continue
            seen.add(digest)
            valid_obs.append(obs)
            dispositions.append({
                "evidence_id": eid, "context_key": ctx,
                "disposition": "VALID_STRUCTURAL"})
            for hyp in _enumerate_for_observation(obs):
                sig = _sig(hyp)
                if sig not in candidates:
                    candidates[sig] = {"hypothesis": hyp, "sources": []}
                if eid not in candidates[sig]["sources"]:
                    candidates[sig]["sources"].append(eid)
        evaluations = []
        for sig, entry in candidates.items():
            hyp = entry["hypothesis"]
            support = []
            contradiction = []
            for obs in valid_obs:
                if len(obs["tokens"]) != int(hyp["length"]):
                    continue
                applied = _apply(hyp, obs["tokens"])
                expected = _extract_delta(obs["before"], obs["after"])
                if applied is not None and applied == expected:
                    support.append(obs.get("evidence_id"))
                else:
                    contradiction.append(obs.get("evidence_id"))
            evaluations.append({
                "signature": sig,
                "hypothesis": hyp,
                "support_evidence_ids": sorted(set(str(x) for x in support)),
                "contradiction_evidence_ids": sorted(set(str(x) for x in contradiction)),
                "support_count": len({str(x) for x in support}),
                "contradiction_count": len({str(x) for x in contradiction}),
            })
        admissible = [ev for ev in evaluations if ev["support_count"] > 0]
        max_support = max((ev["support_count"] for ev in admissible), default=0)
        top = [ev for ev in evaluations
               if ev["support_count"] == max_support and max_support > 0]
        prior_sig = _sig(prior) if prior is not None else None
        outcome = "ABSTAIN"
        selected = None
        reason = "no_unique_reference_decision"
        evidence_need = []
        if len(top) == 1:
            selected = top[0]
            if selected["signature"] == prior_sig:
                outcome = "RETAIN"
                reason = "reference_prior_unique_max_support"
            else:
                outcome = "REVISE"
                reason = "reference_alternative_unique_max_support"
        elif len(top) > 1:
            outcome = "ABSTAIN"
            reason = "reference_competing_admissible_tie"
            evidence_need = ["discriminating_public_observation"]
        else:
            prior_eval = next((ev for ev in evaluations
                               if ev["signature"] == prior_sig), None)
            if (prior_eval and prior_eval["support_count"] == 0
                    and prior_eval["contradiction_count"] >= self.required_corroboration
                    and len(valid_obs) >= self.required_corroboration):
                outcome = "RETRACT"
                reason = "reference_prior_unsupported_and_corroborated_contradicted"
                evidence_need = ["replacement_public_observation"]
            else:
                outcome = "REQUEST_EVIDENCE"
                reason = "reference_insufficient_or_ambiguous_public_evidence"
                evidence_need = ["applicable_public_before_after_observation"]
        return {
            "reference_version": REFERENCE_VERSION,
            "reference_type": "classical_belief_revision_truth_maintenance_reference",
            "separate_from_native_learner": True,
            "outcome": outcome,
            "reason": reason,
            "evidence_need": evidence_need,
            "selected_hypothesis": copy.deepcopy(selected["hypothesis"]) if selected else None,
            "selected_signature": selected["signature"] if selected else None,
            "prior_signature": prior_sig,
            "max_support_count": max_support,
            "evaluations": evaluations,
            "evidence_dispositions": dispositions,
            "valid_evidence_count": len(valid_obs),
            "corroboration_threshold": self.required_corroboration,
        }
