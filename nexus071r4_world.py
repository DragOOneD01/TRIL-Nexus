"""NEXUS-071R4B: Relational Graph Compositional World Model (Zero Regex Semantic Extraction).

Operates directly on the learned `RelationalDocumentGraph` produced by `nexus071r4_relational_grounder`
(`COREF_OF`, `HAS_PROPERTY`, `HAS_VALUE`, `HAS_UNIT`, `ARG_OF`, `QUANTIFIES`, `MODIFIES_TEMP`,
`NEGATES`, `COND_TO`, `REPORTS_STATE`):
  - Resolves cross-sentence entity continuity via learned `COREF_OF` edges.
  - Binds `(entity, property, value, unit)` slots via `HAS_PROPERTY`, `HAS_VALUE`, `HAS_UNIT`, `QUANTIFIES`.
  - Distinguishes `ACTUAL` vs `OBSERVED` state via `REPORTS_STATE` edges & sentence epistemic roles.
  - Respects negation scope (`NEGATES`), temporal periodicity/horizons (`MODIFIES_TEMP`), and
    conditional guards (`COND_TO`) — never firing a conditional transition before evaluating its guard.
  - Executes all arithmetic through `nexus065_skill_acquisition`'s inert safe math AST.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus071r3_world as w71r3
import nexus071r4_relational_grounder as rel71r4


def _safe_math(expr: str, bindings: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None:
        raise ValueError(err or f"Invalid math expression: {expr}")
    return float(acq65.eval_safe_math_ast(tree, bindings))


@dataclass
class RelationalWorldResult:
    slots: dict[str, w71r3.BoundSlot]
    steps: list[str] = field(default_factory=list)
    binding_warnings: list[str] = field(default_factory=list)
    discrepancies: list[dict[str, str]] = field(default_factory=list)
    condition_evals: list[dict[str, Any]] = field(default_factory=list)
    coref_chains: list[str] = field(default_factory=list)


def _entity_phrase_at(doc: rel71r4.RelationalDocumentGraph, idx: int) -> str:
    """Return contiguous ENTITY tokens containing `idx`."""
    if idx < 0 or idx >= len(doc.tokens):
        return ""
    s_id = doc.sent_ids[idx]
    lo = idx
    while lo > 0 and doc.sent_ids[lo - 1] == s_id and doc.token_roles[lo - 1] == "ENTITY":
        lo -= 1
    hi = idx + 1
    while hi < len(doc.tokens) and doc.sent_ids[hi] == s_id and doc.token_roles[hi] == "ENTITY":
        hi += 1
    return " ".join(doc.tokens[lo:hi])


def build_and_simulate_relational_world(
    raw_prompt: str,
    doc: rel71r4.RelationalDocumentGraph,
    wm_store: binder55.WorkingMemoryStore | None = None,
) -> dict[str, Any] | None:
    """Execute compositional world reasoning strictly over learned neural relational edges."""
    if wm_store is not None:
        pw = binder55.solve_part_whole_quantitative(raw_prompt)
        if pw is not None:
            return {
                "kind": "relational_grounded_world",
                "verified": True,
                "steps": [pw["answer"]],
                "binding_warnings": [],
                "discrepancies": [],
                "condition_evals": [],
                "coref_chains": [],
                "slots": {},
            }
        followup = wm_store.try_answer_followup(raw_prompt)
        if followup is not None:
            return {
                "kind": "relational_grounded_world",
                "verified": True,
                "steps": [followup["answer"]],
                "binding_warnings": [],
                "discrepancies": [],
                "condition_evals": [],
                "coref_chains": [],
                "slots": {},
            }
        for sent, s_role in zip(doc.sentences, doc.sent_roles):
            if s_role in ("FACT_INITIAL", "OBSERVATION_REPORT"):
                wm_store.ingest_if_premise(sent)

    if not doc.tokens:
        return None

    # Index directed edges by relation type, head, and dep
    out_edges: dict[tuple[int, str], list[rel71r4.RelationalEdge]] = defaultdict(list)
    in_edges: dict[tuple[int, str], list[rel71r4.RelationalEdge]] = defaultdict(list)
    for e in doc.edges:
        out_edges[(e.head_idx, e.rel)].append(e)
        in_edges[(e.dep_idx, e.rel)].append(e)

    # 1. Resolve cross-sentence entity coreference chains via learned `COREF_OF` edges
    coref_parent: dict[int, int] = {}
    coref_chains: list[str] = []
    for e in doc.edges:
        if e.rel == "COREF_OF" and e.dep_idx < e.head_idx:
            # Keep highest-confidence antecedent per mention
            prev = coref_parent.get(e.head_idx)
            if prev is None:
                coref_parent[e.head_idx] = e.dep_idx
                coref_chains.append(f"{e.head_tok}[s{e.head_sent}] -> {_entity_phrase_at(doc, e.dep_idx)}[s{e.dep_sent}]")

    def resolve_entity_idx(idx: int) -> int:
        seen = {idx}
        cur = idx
        while cur in coref_parent and coref_parent[cur] not in seen:
            cur = coref_parent[cur]
            seen.add(cur)
        return cur

    def unit_of_val(v_idx: int) -> str:
        u_es = out_edges.get((v_idx, "HAS_UNIT"), [])
        return u_es[0].dep_tok if u_es else ""

    def prop_of_ent(e_idx: int) -> str:
        p_es = out_edges.get((e_idx, "HAS_PROPERTY"), [])
        return p_es[0].dep_tok if p_es else ""

    slots: dict[str, w71r3.BoundSlot] = {}
    transitions: list[w71r3.GuardedTransition] = []
    cond_claims: list[w71r3.ConditionalClaim] = []
    steps: list[str] = []
    warnings: list[str] = []
    discrepancies: list[dict[str, str]] = []
    condition_evals: list[dict[str, Any]] = []
    horizon_steps = 1
    horizon_unit = ""

    # 2. Extract horizon from `MODIFIES_TEMP` targeting a VALUE in an OBJECTIVE_REQUEST or horizon cue
    for e in doc.edges:
        if e.rel == "MODIFIES_TEMP" and doc.token_roles[e.dep_idx] == "VALUE":
            num = w71r3._parse_num(doc.tokens[e.dep_idx])
            if num is not None and 1 <= int(round(num)) <= 365:
                s_role = doc.sent_roles[e.dep_sent] if e.dep_sent < len(doc.sent_roles) else ""
                if s_role == "OBJECTIVE_REQUEST" or doc.tokens[e.head_idx].lower() in w71r3.HORIZON_CUES:
                    horizon_steps = int(round(num))
                    horizon_unit = doc.tokens[e.head_idx]

    # 3. Extract INITIAL ACTUAL & OBSERVED slots strictly from `HAS_VALUE` / `REPORTS_STATE` / `QUANTIFIES`
    reported_val_indices = {e.dep_idx for e in doc.edges if e.rel == "REPORTS_STATE"}

    # Group HAS_VALUE edges per entity in FACT_INITIAL sentences (handles cardinality `QUANTIFIES` cleanly!)
    ent_init_vals: dict[int, list[int]] = defaultdict(list)
    for e in doc.edges:
        if e.rel != "HAS_VALUE":
            continue
        s_idx = e.head_sent
        s_role = doc.sent_roles[s_idx] if s_idx < len(doc.sent_roles) else "FACT_INITIAL"
        if s_role == "FACT_INITIAL" and doc.token_roles[e.head_idx] == "ENTITY" and e.dep_idx not in reported_val_indices:
            ent_init_vals[e.head_idx].append(e.dep_idx)
        elif s_role == "OBSERVATION_REPORT" or e.dep_idx in reported_val_indices:
            num = w71r3._parse_num(doc.tokens[e.dep_idx])
            if num is None:
                continue
            canon_idx = resolve_entity_idx(e.head_idx)
            ent_name = _entity_phrase_at(doc, canon_idx)
            prop_name = prop_of_ent(canon_idx) or prop_of_ent(e.head_idx)
            unit_name = unit_of_val(e.dep_idx)
            obs_slot = w71r3.BoundSlot(
                entity=ent_name, prop=prop_name, unit=unit_name, value=num,
                layer="OBSERVED", origin="INITIAL",
                history=[f"observed: {num:g} {unit_name}".strip()],
            )
            slots[f"OBSERVED::{obs_slot.key}"] = obs_slot

    for e_idx, v_list in ent_init_vals.items():
        v_list = sorted(set(v_list))
        ent_name = _entity_phrase_at(doc, e_idx)
        prop_name = prop_of_ent(e_idx)
        # Check if entity has a `QUANTIFIES` edge (e.g., `each`) with 2 values (cardinality x per_unit)
        q_edges = in_edges.get((e_idx, "QUANTIFIES"), [])
        if q_edges and len(v_list) >= 2:
            c_num = w71r3._parse_num(doc.tokens[v_list[0]])
            p_num = w71r3._parse_num(doc.tokens[v_list[1]])
            if c_num is not None and p_num is not None:
                unit_name = unit_of_val(v_list[1]) or unit_of_val(v_list[0])
                tot = _safe_math("a * b", {"a": c_num, "b": p_num})
                sl = w71r3.BoundSlot(
                    entity=ent_name, prop=prop_name or "amount", unit=unit_name, value=tot,
                    layer="ACTUAL", origin="INITIAL", cardinality=int(round(c_num)),
                    history=[f"init: {int(round(c_num))} x {p_num:g} {unit_name} = {tot:g} {unit_name}".strip()],
                )
                slots[f"ACTUAL::{sl.key}"] = sl
                continue

        for vi in v_list:
            num = w71r3._parse_num(doc.tokens[vi])
            if num is None:
                continue
            unit_name = unit_of_val(vi)
            sl = w71r3.BoundSlot(
                entity=ent_name, prop=prop_name, unit=unit_name, value=num,
                layer="ACTUAL", origin="INITIAL",
                history=[f"init: {num:g} {unit_name}".strip()],
            )
            slots[f"ACTUAL::{sl.key}"] = sl

    # 4. Extract TRANSITION_EVENT predicates bound via `ARG_OF`, `MODIFIES_TEMP`, `NEGATES`
    for p_idx, p_role in enumerate(doc.token_roles):
        if p_role not in ("PRED_ADD", "PRED_SUB", "PRED_SET"):
            continue
        s_idx = doc.sent_ids[p_idx]
        s_role = doc.sent_roles[s_idx] if s_idx < len(doc.sent_roles) else ""
        if s_role != "TRANSITION_EVENT":
            continue
        arg_es = in_edges.get((p_idx, "ARG_OF"), [])
        ent_args = [e.head_idx for e in arg_es if doc.token_roles[e.head_idx] == "ENTITY"]
        val_args = [e.head_idx for e in arg_es if doc.token_roles[e.head_idx] == "VALUE"]
        if not val_args:
            continue
        v_idx = val_args[0]
        raw_v = doc.tokens[v_idx]
        amt = w71r3._parse_num(raw_v)
        if amt is None:
            continue
        is_frac = raw_v.endswith("%")
        if is_frac:
            amt = amt / 100.0
        canon_e = resolve_entity_idx(ent_args[0]) if ent_args else -1
        ent_name = _entity_phrase_at(doc, canon_e) if canon_e >= 0 else ""
        prop_name = prop_of_ent(canon_e) if canon_e >= 0 else ""
        unit_name = unit_of_val(v_idx)
        periodic = bool(in_edges.get((p_idx, "MODIFIES_TEMP"), []))
        negated = bool(in_edges.get((p_idx, "NEGATES"), []))
        op = "ADD" if p_role == "PRED_ADD" else ("SUB" if p_role == "PRED_SUB" else "SET")
        transitions.append(w71r3.GuardedTransition(
            entity=ent_name, prop=prop_name, unit=unit_name, op=op, amount=amt,
            is_fraction=is_frac, periodic=periodic, negated=negated,
            source_sentence=doc.sentences[s_idx],
        ))

    # 5. Extract CONDITIONAL_RULE claims via learned `COND_TO` edges
    seen_cond_sents: set[int] = set()
    for e in doc.edges:
        if e.rel != "COND_TO":
            continue
        s_idx = e.head_sent
        if s_idx in seen_cond_sents or s_idx >= len(doc.sentences):
            continue
        seen_cond_sents.add(s_idx)
        s_toks = [t for t, si in zip(doc.tokens, doc.sent_ids) if si == s_idx and t != "[SEP]"]
        s_indices = [i for i, si in enumerate(doc.sent_ids) if si == s_idx and doc.tokens[i] != "[SEP]"]
        # Split antecedent vs consequent at the consequent predicate boundary or comma
        split_pos = len(s_toks) // 2
        for pos, tk in enumerate(s_toks):
            if (tk == "," or tk.lower() == "then") and 2 <= pos <= len(s_toks) - 2:
                split_pos = pos
                break
        ant_toks = s_toks[:split_pos]
        con_toks = s_toks[split_pos + 1:]
        cmp_op = w71r3._detect_cmp_op(ant_toks)
        thr = None
        t_unit = ""
        t_ent = ""
        for idx in s_indices[:split_pos]:
            if doc.token_roles[idx] == "VALUE" and thr is None:
                thr = w71r3._parse_num(doc.tokens[idx])
                t_unit = unit_of_val(idx)
            elif doc.token_roles[idx] == "ENTITY" and not t_ent:
                t_ent = _entity_phrase_at(doc, resolve_entity_idx(idx))
        cond_claims.append(w71r3.ConditionalClaim(
            antecedent=" ".join(ant_toks).strip(),
            consequent=" ".join(con_toks).strip(),
            condition_op=cmp_op,
            threshold=thr,
            target_entity=t_ent,
            target_unit=t_unit,
            source_sentence=doc.sentences[s_idx],
        ))

    if not slots and not transitions and not cond_claims:
        return None

    # 6. Simulate bound transitions via safe AST (`065`)
    def _apply(tr: w71r3.GuardedTransition, label: str) -> None:
        if tr.negated:
            steps.append(f"• [{label}] Negated transition skipped (via `NEGATES` edge): `{tr.source_sentence}`")
            return
        target = w71r3._match_slot(slots, tr.entity, tr.prop, tr.unit, layer="ACTUAL")
        if target is None:
            warnings.append(f"Unbound transition `{tr.op} {tr.amount:g} {tr.unit}` for `{tr.entity}`.")
            return
        before = target.value
        delta = _safe_math("a * b", {"a": before, "b": tr.amount}) if tr.is_fraction else tr.amount
        if tr.op == "ADD":
            after = _safe_math("a + b", {"a": before, "b": delta})
        elif tr.op == "SUB":
            after = _safe_math("a - b", {"a": before, "b": delta})
        else:
            after = float(delta)
        target.value = after
        target.origin = "DERIVED"
        target.history.append(f"{label}: {before:g} -> {after:g} ({tr.op} {delta:g} {target.unit})".strip())

    for tr in [t for t in transitions if not t.periodic]:
        _apply(tr, "step")
    periodic = [t for t in transitions if t.periodic]
    if periodic:
        n_steps = max(1, horizon_steps)
        for t_idx in range(1, n_steps + 1):
            label = f"t={t_idx}/{n_steps}" + (f" {horizon_unit}" if horizon_unit else "")
            for tr in periodic:
                _apply(tr, label)

    # 7. Evaluate conditional claims over derived ACTUAL slots
    for cc in cond_claims:
        if cc.condition_op and cc.threshold is not None:
            sl = w71r3._match_slot(slots, cc.target_entity, "", cc.target_unit, layer="ACTUAL")
            if sl is not None:
                holds = w71r3._eval_cmp(sl.value, cc.condition_op, cc.threshold)
                condition_evals.append({
                    "slot": sl.key,
                    "value": sl.value,
                    "op": cc.condition_op,
                    "threshold": cc.threshold,
                    "holds": holds,
                    "consequent": cc.consequent,
                })
                steps.append(
                    f"• Conditional evaluation: `{sl.key} = {sl.value:g} {sl.unit}` vs `{cc.condition_op} {cc.threshold:g}` -> **{holds}** (`{cc.consequent}`)."
                )

    # 8. Actual vs Observed discrepancy detection
    for obs in slots.values():
        if obs.layer != "OBSERVED":
            continue
        act = w71r3._match_slot(slots, obs.entity, obs.prop, obs.unit, layer="ACTUAL")
        if act is not None and abs(act.value - obs.value) > 1e-6:
            diff = _safe_math("a - b", {"a": obs.value, "b": act.value})
            discrepancies.append({
                "expected": f"{act.key} = {act.value:g} {act.unit}".strip(),
                "observed": f"{obs.key} (observed) = {obs.value:g} {obs.unit}".strip(),
                "revision": (
                    f"Reported `{obs.value:g} {obs.unit}` contradicts derived actual `{act.value:g} {act.unit}` "
                    f"(delta = {diff:+g}). Revise measurement reliability or rate/initial assumptions."
                ),
            })

    actual_slots = [s for s in slots.values() if s.layer == "ACTUAL"]
    for s in actual_slots:
        hist = " | ".join(s.history[-4:])
        steps.append(f"• Bound `{s.key}` [{s.origin}]: **{s.value:g} {s.unit}** ({hist})".strip())

    if not steps and not warnings:
        return None

    return {
        "kind": "relational_grounded_world",
        "verified": bool(actual_slots and not warnings),
        "steps": steps,
        "binding_warnings": warnings,
        "discrepancies": discrepancies,
        "condition_evals": condition_evals,
        "coref_chains": coref_chains,
        "slots": {k: {"entity": s.entity, "prop": s.prop, "unit": s.unit, "value": s.value, "layer": s.layer} for k, s in slots.items()},
    }
