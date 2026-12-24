"""NEXUS-073A: Generic Typed-State Invariant + Reused NEXUS-071R3 Temporal/Conditional Execution.

Enforces strict semantic separation between 4 quantity roles over `RelationalDocumentGraph`:
  1. `INITIAL_STATE`         : Only from non-conditional, non-observation, non-objective initial facts;
                               once bound, NEVER overwritten by a threshold, observation, or horizon!
  2. `CONDITIONAL_THRESHOLD` : Values inside conditional sentences (`COND_TO` / `COND_MARKER` /
                               `CONDITIONAL_RULE`) belong strictly to `ConditionalClaim` / guards.
  3. `OBSERVED_REPORT`       : Values under `REPORTS_STATE` / `OBSERVATION_REPORT` stay in `OBSERVED` layer.
  4. `HORIZON_DURATION`      : Values paired with horizon temporal markers (`after/over/for/within/during`)
                               set `horizon_steps` for periodic recurrence (reusing `nexus071r3_world`).

Zero neural retraining; zero regex semantic extraction; zero Kestrel-specific or benchmark-specific rules.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus071r3_world as w71r3
import nexus071r4_relational_grounder as r4
import nexus071r4_world as w71r4


COND_CUES = frozenset({"if", "when", "whenever", "unless", "provided"})


def _safe_math(expr: str, bindings: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None:
        raise ValueError(err or f"Invalid math expression: {expr}")
    return float(acq65.eval_safe_math_ast(tree, bindings))


def _sent_token_indices(doc: r4.RelationalDocumentGraph, s_idx: int) -> list[int]:
    return [i for i, si in enumerate(doc.sent_ids) if si == s_idx and doc.tokens[i] != "[SEP]"]


def _classify_sentence_layer(
    doc: r4.RelationalDocumentGraph,
    s_idx: int,
    cond_sents: set[int],
    obs_sents: set[int],
) -> str:
    """Classify each sentence into a mutually exclusive semantic layer (Typed-State Invariant)."""
    s_role = doc.sent_roles[s_idx] if s_idx < len(doc.sent_roles) else "FACT_INITIAL"
    idxs = _sent_token_indices(doc, s_idx)
    toks_low = [doc.tokens[i].lower() for i in idxs]
    roles_s = [doc.token_roles[i] for i in idxs]

    # 1. Objective / question sentence
    if s_role == "OBJECTIVE_REQUEST" or "?" in toks_low or "OBJ_VERB" in roles_s:
        return "OBJECTIVE_REQUEST"

    # 2. Conditional rule sentence (NEVER allowed to write INITIAL_STATE!)
    if (
        s_idx in cond_sents
        or s_role == "CONDITIONAL_RULE"
        or "COND_MARKER" in roles_s
        or (toks_low and toks_low[0] in COND_CUES)
    ):
        return "CONDITIONAL_RULE"

    # 3. Observation / reported state sentence (writes strictly to OBSERVED layer!)
    if s_idx in obs_sents or s_role == "OBSERVATION_REPORT":
        return "OBSERVATION_REPORT"

    # 4. Transition event sentence (periodic or one-shot delta)
    if (
        s_role == "TRANSITION_EVENT"
        or any(r in ("PRED_ADD", "PRED_SUB") for r in roles_s)
    ):
        return "TRANSITION_EVENT"

    return "FACT_INITIAL"


def build_and_simulate_typed_world(
    raw_prompt: str,
    doc: r4.RelationalDocumentGraph,
    wm_store: binder55.WorkingMemoryStore | None = None,
) -> dict[str, Any] | None:
    """Execute compositional state reasoning with strict Typed-State Invariants & R3 temporal/conditional recurrence."""
    # 1. Preserve native `055` Part-Whole & Working-Memory follow-up competencies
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
        for sent, sr in zip(doc.sentences, doc.sent_roles):
            if sr in ("FACT_INITIAL", "OBSERVATION_REPORT"):
                wm_store.ingest_if_premise(sent)

    if not doc.tokens:
        return None

    out_edges: dict[tuple[int, str], list[r4.RelationalEdge]] = defaultdict(list)
    in_edges: dict[tuple[int, str], list[r4.RelationalEdge]] = defaultdict(list)
    for e in doc.edges:
        out_edges[(e.head_idx, e.rel)].append(e)
        in_edges[(e.dep_idx, e.rel)].append(e)

    # Identify conditional & observation sentences from neural relational edges
    cond_sents = {e.head_sent for e in doc.edges if e.rel == "COND_TO"}
    obs_sents = {e.head_sent for e in doc.edges if e.rel == "REPORTS_STATE"}
    reported_val_indices = {e.dep_idx for e in doc.edges if e.rel == "REPORTS_STATE"}

    sent_layers = [
        _classify_sentence_layer(doc, si, cond_sents, obs_sents)
        for si in range(len(doc.sentences))
    ]

    # 2. Cross-sentence entity coreference chains (`COREF_OF`)
    coref_parent: dict[int, int] = {}
    coref_chains: list[str] = []
    for e in doc.edges:
        if e.rel == "COREF_OF" and e.dep_idx < e.head_idx:
            if e.head_idx not in coref_parent:
                coref_parent[e.head_idx] = e.dep_idx
                coref_chains.append(
                    f"{e.head_tok}[s{e.head_sent}] -> {w71r4._entity_phrase_at(doc, e.dep_idx)}[s{e.dep_sent}]"
                )

    def resolve_entity_idx(idx: int) -> int:
        seen = {idx}
        cur = idx
        while cur in coref_parent and coref_parent[cur] not in seen:
            cur = coref_parent[cur]
            seen.add(cur)
        return cur

    def unit_of_val(v_idx: int) -> str:
        u_es = out_edges.get((v_idx, "HAS_UNIT"), [])
        if u_es:
            return u_es[0].dep_tok
        # Adjacent neural `UNIT` token right after `VALUE` (from R3 span proximity)
        if v_idx + 1 < len(doc.tokens) and doc.sent_ids[v_idx + 1] == doc.sent_ids[v_idx]:
            if doc.token_roles[v_idx + 1] == "UNIT":
                return doc.tokens[v_idx + 1]
        return ""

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
    last_entity = ""

    # 3. Extract HORIZON_DURATION from `MODIFIES_TEMP` OR neural token roles in OBJECTIVE/horizon phrases (reused from R3!)
    for e in doc.edges:
        if e.rel == "MODIFIES_TEMP" and doc.token_roles[e.dep_idx] == "VALUE":
            num = w71r3._parse_num(doc.tokens[e.dep_idx])
            if num is not None and 1 <= int(round(num)) <= 365:
                s_layer = sent_layers[e.dep_sent] if e.dep_sent < len(sent_layers) else ""
                if s_layer == "OBJECTIVE_REQUEST" or doc.tokens[e.head_idx].lower() in w71r3.HORIZON_CUES:
                    horizon_steps = int(round(num))
                    horizon_unit = doc.tokens[e.head_idx]

    if horizon_steps == 1:
        # Check horizon cue + VALUE + temporal unit inside OBJECTIVE_REQUEST (exact R3 recurrence rule)
        for si, layer in enumerate(sent_layers):
            idxs = _sent_token_indices(doc, si)
            lows = [doc.tokens[i].lower() for i in idxs]
            if not (set(lows) & w71r3.HORIZON_CUES):
                continue
            for pos, g_i in enumerate(idxs):
                if doc.tokens[g_i].lower() in w71r3.HORIZON_CUES:
                    for off in range(1, min(4, len(idxs) - pos)):
                        cand_i = idxs[pos + off]
                        num = w71r3._parse_num(doc.tokens[cand_i])
                        if num is not None and 1 <= int(round(num)) <= 365:
                            horizon_steps = int(round(num))
                            if pos + off + 1 < len(idxs):
                                horizon_unit = doc.tokens[idxs[pos + off + 1]]
                            break

    # 4. Typed-State Extraction per Sentence Layer (STRICT separation!)
    for si, layer in enumerate(sent_layers):
        idxs = _sent_token_indices(doc, si)
        if not idxs:
            continue
        s_toks = [doc.tokens[i] for i in idxs]
        s_roles_tok = [doc.token_roles[i] for i in idxs]
        lows_set = {t.lower() for t in s_toks}

        ent_idxs = [i for i in idxs if doc.token_roles[i] == "ENTITY"]
        prop_idxs = [i for i in idxs if doc.token_roles[i] == "PROPERTY"]
        val_idxs = [i for i in idxs if doc.token_roles[i] == "VALUE" and w71r3._parse_num(doc.tokens[i]) is not None]
        if ent_idxs:
            last_entity = w71r4._entity_phrase_at(doc, resolve_entity_idx(ent_idxs[0]))

        # A. INITIAL_STATE (ONLY from FACT_INITIAL; NEVER overwritten by later conditional/observation values!)
        if layer == "FACT_INITIAL":
            bound_from_edges = False
            ent_vals: dict[int, list[int]] = defaultdict(list)
            for e in doc.edges:
                if e.rel == "HAS_VALUE" and e.head_sent == si and e.dep_sent == si and e.dep_idx not in reported_val_indices:
                    if doc.token_roles[e.head_idx] == "ENTITY":
                        ent_vals[e.head_idx].append(e.dep_idx)

            for e_i, v_list in ent_vals.items():
                v_list = sorted(set(v_list))
                ent_name = w71r4._entity_phrase_at(doc, resolve_entity_idx(e_i))
                prop_name = prop_of_ent(e_i) or (doc.tokens[prop_idxs[0]] if prop_idxs else "")
                q_edges = in_edges.get((e_i, "QUANTIFIES"), [])
                if q_edges and len(v_list) >= 2:
                    c_n, p_n = w71r3._parse_num(doc.tokens[v_list[0]]), w71r3._parse_num(doc.tokens[v_list[1]])
                    if c_n is not None and p_n is not None:
                        u_n = unit_of_val(v_list[1]) or unit_of_val(v_list[0])
                        tot = _safe_math("a * b", {"a": c_n, "b": p_n})
                        sl = w71r3.BoundSlot(
                            entity=ent_name, prop=prop_name or "amount", unit=u_n, value=tot,
                            layer="ACTUAL", origin="INITIAL", cardinality=int(round(c_n)),
                            history=[f"init: {int(round(c_n))} x {p_n:g} {u_n} = {tot:g} {u_n}".strip()],
                        )
                        slot_k = f"ACTUAL::{sl.key}"
                        if slot_k not in slots:
                            slots[slot_k] = sl
                        bound_from_edges = True
                        continue
                for vi in v_list:
                    num = w71r3._parse_num(doc.tokens[vi])
                    if num is None:
                        continue
                    u_n = unit_of_val(vi)
                    sl = w71r3.BoundSlot(
                        entity=ent_name, prop=prop_name, unit=u_n, value=num,
                        layer="ACTUAL", origin="INITIAL",
                        history=[f"init: {num:g} {u_n}".strip()],
                    )
                    slot_k = f"ACTUAL::{sl.key}"
                    if slot_k not in slots:
                        slots[slot_k] = sl
                    bound_from_edges = True

            # Fallback within FACT_INITIAL only (using neural token roles if `HAS_VALUE` edge was below threshold)
            if not bound_from_edges and val_idxs and (ent_idxs or prop_idxs):
                ent_name = w71r4._entity_phrase_at(doc, resolve_entity_idx(ent_idxs[0])) if ent_idxs else last_entity
                prop_name = doc.tokens[prop_idxs[0]] if prop_idxs else ""
                for vi in val_idxs:
                    num = w71r3._parse_num(doc.tokens[vi])
                    if num is None:
                        continue
                    u_n = unit_of_val(vi)
                    sl = w71r3.BoundSlot(
                        entity=ent_name, prop=prop_name, unit=u_n, value=num,
                        layer="ACTUAL", origin="INITIAL",
                        history=[f"init: {num:g} {u_n}".strip()],
                    )
                    slot_k = f"ACTUAL::{sl.key}"
                    if slot_k not in slots:
                        slots[slot_k] = sl

        # B. TRANSITION_EVENT (periodic or one-shot delta)
        elif layer == "TRANSITION_EVENT":
            pred_idxs = [i for i in idxs if doc.token_roles[i] in ("PRED_ADD", "PRED_SUB", "PRED_SET")]
            is_periodic = bool(
                any(in_edges.get((pi, "MODIFIES_TEMP"), []) for pi in pred_idxs)
                or (any(r == "TEMP_MARKER" for r in s_roles_tok) and bool(lows_set & w71r3.PERIODIC_CUES))
                or bool(lows_set & w71r3.PERIODIC_CUES)
            )
            negated = bool(
                any(in_edges.get((pi, "NEGATES"), []) for pi in pred_idxs)
                or any(r == "NEGATION" for r in s_roles_tok)
            )
            if not pred_idxs:
                continue
            for p_i in pred_idxs:
                p_role = doc.token_roles[p_i]
                if p_role not in ("PRED_ADD", "PRED_SUB"):
                    continue
                arg_es = in_edges.get((p_i, "ARG_OF"), [])
                ent_args = [e.head_idx for e in arg_es if doc.token_roles[e.head_idx] == "ENTITY"]
                val_args = [e.head_idx for e in arg_es if doc.token_roles[e.head_idx] == "VALUE"]
                if not val_args and val_idxs:
                    val_args = [val_idxs[0]]
                if not val_args:
                    continue
                v_i = val_args[0]
                raw_v = doc.tokens[v_i]
                amt = w71r3._parse_num(raw_v)
                if amt is None:
                    continue
                is_frac = raw_v.endswith("%")
                if is_frac:
                    amt = amt / 100.0
                if ent_args:
                    canon_e = resolve_entity_idx(ent_args[0])
                    ent_name = w71r4._entity_phrase_at(doc, canon_e)
                elif ent_idxs:
                    canon_e = resolve_entity_idx(ent_idxs[0])
                    ent_name = w71r4._entity_phrase_at(doc, canon_e)
                else:
                    ent_name = last_entity
                prop_name = prop_of_ent(resolve_entity_idx(ent_args[0])) if ent_args else (doc.tokens[prop_idxs[0]] if prop_idxs else "")
                u_n = unit_of_val(v_i)
                transitions.append(w71r3.GuardedTransition(
                    entity=ent_name, prop=prop_name, unit=u_n,
                    op="ADD" if p_role == "PRED_ADD" else "SUB",
                    amount=amt, is_fraction=is_frac, periodic=is_periodic, negated=negated,
                    source_sentence=doc.sentences[si],
                ))

        # C. CONDITIONAL_RULE (STRICTLY produces ConditionalClaim / Guard — NEVER touches INITIAL_STATE!)
        elif layer == "CONDITIONAL_RULE":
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
            t_prop = ""
            for g_i in idxs[:split_pos]:
                rl = doc.token_roles[g_i]
                if rl == "VALUE" and thr is None:
                    thr = w71r3._parse_num(doc.tokens[g_i])
                    t_unit = unit_of_val(g_i)
                elif rl == "ENTITY" and not t_ent:
                    t_ent = w71r4._entity_phrase_at(doc, resolve_entity_idx(g_i))
                elif rl == "PROPERTY" and not t_prop:
                    t_prop = doc.tokens[g_i]
            cond_claims.append(w71r3.ConditionalClaim(
                antecedent=" ".join(ant_toks).strip(),
                consequent=" ".join(con_toks).strip(),
                condition_op=cmp_op,
                threshold=thr,
                target_entity=t_ent or t_prop or last_entity,
                target_unit=t_unit,
                source_sentence=doc.sentences[si],
            ))

        # D. OBSERVATION_REPORT (writes STRICTLY to OBSERVED layer!)
        elif layer == "OBSERVATION_REPORT":
            for vi in val_idxs:
                num = w71r3._parse_num(doc.tokens[vi])
                if num is None:
                    continue
                ent_name = w71r4._entity_phrase_at(doc, resolve_entity_idx(ent_idxs[0])) if ent_idxs else last_entity
                prop_name = doc.tokens[prop_idxs[0]] if prop_idxs else ""
                u_n = unit_of_val(vi)
                obs_sl = w71r3.BoundSlot(
                    entity=ent_name, prop=prop_name, unit=u_n, value=num,
                    layer="OBSERVED", origin="INITIAL",
                    history=[f"observed: {num:g} {u_n}".strip()],
                )
                slots[f"OBSERVED::{obs_sl.key}"] = obs_sl

    if not slots and not transitions and not cond_claims:
        return None

    # 5. Simulate bound transitions across temporal horizon (reused R3 recurrence via safe AST `065`)
    def _apply(tr: w71r3.GuardedTransition, label: str) -> None:
        if tr.negated:
            steps.append(f"• [{label}] Negated transition skipped: `{tr.source_sentence}`")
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

    # 6. Evaluate conditional thresholds against final DERIVED ACTUAL state
    for cc in cond_claims:
        if cc.condition_op and cc.threshold is not None:
            sl = w71r3._match_slot(slots, cc.target_entity, "", cc.target_unit, layer="ACTUAL")
            if sl is None:
                # Try matching by property/unit if target_entity held a property name
                sl = w71r3._match_slot(slots, "", cc.target_entity, cc.target_unit, layer="ACTUAL")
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

    # 7. Actual vs Observed discrepancy check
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
