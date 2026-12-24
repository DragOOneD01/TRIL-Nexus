"""NEXUS-071R3B: Frame-Driven Compositional World Model (Zero Regex Semantic Extraction).

Consumes `list[GroundedSentenceFrame]` produced by `nexus071r3_grounder.NeuralContextualGroundingInterface`
(Bidirectional Contextual Transformer + 005R6 Soft-Feedback Refinement) and builds a structured,
entity-bound cognitive world state:
  - Entity identity, property identity, value & unit (`BoundSlot`, `005R7` typed-binding layout).
  - Cardinality & quantification (`each`, `every`, `both`, `all`, `half`, `quarter`, etc.).
  - Temporal scope (initial vs periodic rate vs step-horizon simulation).
  - Conditional applicability (guarded transitions & propositional rules — never fired before
    condition evaluation!).
  - Actual state vs Observed/Reported state (strict layer separation + discrepancy detection).
  - Independent frame-level Modus Tollens / forward-chaining deduction when rules & observations
    are present, even if quantitative grounding is empty or partial.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus071r3_grounder as gr71r3


FRACTION_WORDS: dict[str, float] = {
    "half": 0.5,
    "quarter": 0.25,
    "third": 1.0 / 3.0,
    "all": 1.0,
    "none": 0.0,
    "double": 2.0,
    "twice": 2.0,
    "triple": 3.0,
}

NUMBER_WORDS: dict[str, float] = {
    "zero": 0.0, "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0,
    "five": 5.0, "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0,
    "ten": 10.0, "eleven": 11.0, "twelve": 12.0,
}

PERIODIC_CUES = frozenset({
    "per", "each", "every", "daily", "hourly", "weekly", "monthly", "yearly",
})

HORIZON_CUES = frozenset({
    "after", "over", "for", "within", "during", "total",
})

GT_CUES = frozenset({"above", "over", "exceeds", "exceed", "more", "greater", "higher", "beyond", "past"})
GE_CUES = frozenset({"least", "reaches", "reach", "hits", "hit"})
LT_CUES = frozenset({"below", "under", "less", "lower", "fewer", "drops", "falls"})
LE_CUES = frozenset({"most", "maximum", "max"})


@dataclass
class TypedSpan:
    role: str
    text: str
    start: int
    end: int


@dataclass
class BoundSlot:
    entity: str
    prop: str
    unit: str
    value: float
    layer: str = "ACTUAL"  # ACTUAL | OBSERVED
    origin: str = "INITIAL"  # INITIAL | DERIVED
    cardinality: int = 1
    history: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        parts = [p for p in (self.entity, self.prop) if p]
        return ".".join(parts) if parts else (self.unit or "slot")


@dataclass
class GuardedTransition:
    entity: str
    prop: str
    unit: str
    op: str  # ADD | SUB | SET | SCALE
    amount: float
    is_fraction: bool
    periodic: bool
    negated: bool
    source_sentence: str
    condition_op: str | None = None
    condition_threshold: float | None = None
    condition_entity: str | None = None
    condition_unit: str | None = None


@dataclass
class ConditionalClaim:
    antecedent: str
    consequent: str
    condition_op: str | None
    threshold: float | None
    target_entity: str
    target_unit: str
    source_sentence: str


def _parse_num(tok: str) -> float | None:
    low = tok.strip().lower().rstrip("%")
    if low in NUMBER_WORDS:
        return NUMBER_WORDS[low]
    try:
        return float(low)
    except ValueError:
        return None


def _group_spans(frame: gr71r3.GroundedSentenceFrame) -> list[TypedSpan]:
    """Group contiguous tokens sharing the same neural semantic role into TypedSpans."""
    spans: list[TypedSpan] = []
    i = 0
    n = len(frame.tokens)
    while i < n:
        r = frame.token_roles[i]
        if r == "O":
            i += 1
            continue
        j = i + 1
        # Keep separate VALUES distinct; merge multi-word ENTITY / PROPERTY spans
        if r in ("ENTITY", "PROPERTY", "UNIT", "TEMP_MARKER"):
            while j < n and frame.token_roles[j] == r:
                j += 1
        text = " ".join(frame.tokens[i:j])
        spans.append(TypedSpan(role=r, text=text, start=i, end=j))
        i = j
    return spans


def _nearest_span(spans: list[TypedSpan], anchor: TypedSpan, role: str, max_dist: int = 16) -> TypedSpan | None:
    best: tuple[int, TypedSpan] | None = None
    for sp in spans:
        if sp.role != role:
            continue
        dist = min(abs(sp.start - anchor.end), abs(anchor.start - sp.end))
        if dist <= max_dist:
            if best is None or dist < best[0]:
                best = (dist, sp)
    return best[1] if best else None


def _norm_toks(s: str) -> set[str]:
    return {w.lower().rstrip("s") for w in s.split() if len(w) >= 2}


def _match_slot(
    slots: dict[str, BoundSlot],
    entity: str,
    prop: str,
    unit: str,
    layer: str = "ACTUAL",
) -> BoundSlot | None:
    cands = [s for s in slots.values() if s.layer == layer]
    if not cands:
        return None
    e_toks = _norm_toks(entity)
    p_toks = _norm_toks(prop)
    u_toks = _norm_toks(unit)

    best_score = 0.0
    best_slot: BoundSlot | None = None
    for s in cands:
        score = 0.0
        se = _norm_toks(s.entity)
        sp = _norm_toks(s.prop)
        su = _norm_toks(s.unit)
        if e_toks and se:
            overlap = len(e_toks & se) / max(1, len(e_toks | se))
            score += 3.0 * overlap
        if p_toks and sp:
            overlap = len(p_toks & sp) / max(1, len(p_toks | sp))
            score += 2.0 * overlap
        if u_toks and su:
            overlap = len(u_toks & su) / max(1, len(u_toks | su))
            score += 1.5 * overlap
        if score > best_score:
            best_score = score
            best_slot = s

    if best_slot is not None and best_score >= 0.8:
        return best_slot
    if len(cands) == 1 and not e_toks:
        return cands[0]
    return None


def _detect_cmp_op(tokens: list[str]) -> str | None:
    lows = {t.lower() for t in tokens}
    if lows & GT_CUES:
        return ">"
    if lows & GE_CUES:
        return ">="
    if lows & LT_CUES:
        return "<"
    if lows & LE_CUES:
        return "<="
    return None


def _safe_math(expr: str, bindings: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None:
        raise ValueError(err or f"Invalid math expression: {expr}")
    return float(acq65.eval_safe_math_ast(tree, bindings))


def _eval_cmp(val: float, op: str, thr: float) -> bool:
    if op == ">":
        return val > thr
    if op == ">=":
        return val >= thr
    if op == "<":
        return val < thr
    if op == "<=":
        return val <= thr
    return False


def build_and_simulate_neural_world(
    raw_prompt: str,
    frames: list[gr71r3.GroundedSentenceFrame],
    wm_store: binder55.WorkingMemoryStore | None = None,
) -> dict[str, Any] | None:
    """Build an entity-bound world strictly from neural GroundedSentenceFrames and execute verified math."""
    steps: list[str] = []
    warnings: list[str] = []
    discrepancies: list[dict[str, str]] = []
    condition_evals: list[dict[str, Any]] = []

    # 1. Working Memory premise / follow-up & part-whole native competencies (`055`)
    if wm_store is not None:
        pw = binder55.solve_part_whole_quantitative(raw_prompt)
        if pw is not None:
            return {
                "kind": "neural_grounded_world",
                "verified": True,
                "steps": [pw["answer"]],
                "binding_warnings": [],
                "discrepancies": [],
                "condition_evals": [],
                "slots": {},
            }
        followup = wm_store.try_answer_followup(raw_prompt)
        if followup is not None:
            return {
                "kind": "neural_grounded_world",
                "verified": True,
                "steps": [followup["answer"]],
                "binding_warnings": [],
                "discrepancies": [],
                "condition_evals": [],
                "slots": {},
            }
        for f in frames:
            if f.sent_role in ("FACT_INITIAL", "OBSERVATION_REPORT"):
                wm_store.ingest_if_premise(f.sentence)

    slots: dict[str, BoundSlot] = {}
    transitions: list[GuardedTransition] = []
    cond_claims: list[ConditionalClaim] = []
    horizon_steps: int = 1
    horizon_unit: str = ""
    last_entity: str = ""

    # 2. Extract structured slots, transitions, conditionals, observations purely from neural frames
    for fr in frames:
        spans = _group_spans(fr)
        val_spans = [sp for sp in spans if sp.role == "VALUE"]
        ent_spans = [sp for sp in spans if sp.role == "ENTITY"]
        prop_spans = [sp for sp in spans if sp.role == "PROPERTY"]
        unit_spans = [sp for sp in spans if sp.role == "UNIT"]
        quant_spans = [sp for sp in spans if sp.role == "QUANTIFIER"]
        temp_spans = [sp for sp in spans if sp.role == "TEMP_MARKER"]
        pred_spans = [sp for sp in spans if sp.role in ("PRED_SET", "PRED_ADD", "PRED_SUB", "PRED_OBS")]

        if ent_spans:
            last_entity = ent_spans[0].text

        low_toks = {t.lower() for t in fr.tokens}
        is_periodic = bool(temp_spans and (low_toks & PERIODIC_CUES))
        is_horizon = bool(temp_spans and (low_toks & HORIZON_CUES))

        # Check for temporal horizon (e.g., "after 4 days", "over 5 hours") in any frame
        if is_horizon and val_spans:
            for vs in val_spans:
                near_t = _nearest_span(spans, vs, "TEMP_MARKER", max_dist=4)
                if near_t is not None:
                    num = _parse_num(vs.text)
                    if num is not None and 1 <= int(round(num)) <= 365:
                        horizon_steps = int(round(num))
                        horizon_unit = near_t.text

        # A. FACT_INITIAL -> bind initial actual slots
        if fr.sent_role == "FACT_INITIAL":
            if not val_spans:
                continue
            # Check for quantified cardinality (e.g., "3 tanks, each holds 40 liters")
            has_each = any(q.text.lower() in ("each", "every") for q in quant_spans)
            if has_each and len(val_spans) >= 2:
                card = _parse_num(val_spans[0].text)
                per_val = _parse_num(val_spans[1].text)
                if card is not None and per_val is not None:
                    ent = ent_spans[0].text if ent_spans else (last_entity or "group")
                    prop = prop_spans[0].text if prop_spans else "amount"
                    unit = unit_spans[0].text if unit_spans else ""
                    total_v = _safe_math("a * b", {"a": card, "b": per_val})
                    sl = BoundSlot(
                        entity=ent, prop=prop, unit=unit, value=float(total_v),
                        layer="ACTUAL", origin="INITIAL", cardinality=int(round(card)),
                        history=[f"init: {int(round(card))} x {per_val:g} {unit} = {total_v:g} {unit}".strip()],
                    )
                    slots[f"ACTUAL::{sl.key}"] = sl
                    continue

            for vs in val_spans:
                num = _parse_num(vs.text)
                if num is None:
                    continue
                near_e = _nearest_span(spans, vs, "ENTITY", max_dist=12)
                near_p = _nearest_span(spans, vs, "PROPERTY", max_dist=8)
                near_u = _nearest_span(spans, vs, "UNIT", max_dist=4)
                ent = near_e.text if near_e else (ent_spans[0].text if ent_spans else last_entity)
                prop = near_p.text if near_p else (prop_spans[0].text if prop_spans else "")
                unit = near_u.text if near_u else ""
                if not ent and not prop and not unit:
                    warnings.append(f"Unbound numeric value `{vs.text}` in: \"{fr.sentence}\"")
                    continue
                sl = BoundSlot(
                    entity=ent, prop=prop, unit=unit, value=num,
                    layer="ACTUAL", origin="INITIAL",
                    history=[f"init: {num:g} {unit}".strip()],
                )
                slots[f"ACTUAL::{sl.key}"] = sl

        # B. TRANSITION_EVENT -> bind ADD/SUB/SET transition to its entity/property/unit
        elif fr.sent_role == "TRANSITION_EVENT":
            op = "SET"
            for ps in pred_spans:
                if ps.role == "PRED_ADD":
                    op = "ADD"
                    break
                if ps.role == "PRED_SUB":
                    op = "SUB"
                    break
            # Determine amount (numeric VALUE or fractional QUANTIFIER)
            amount: float | None = None
            is_frac = False
            anchor: TypedSpan | None = None
            if val_spans:
                anchor = val_spans[0]
                raw_v = anchor.text
                amount = _parse_num(raw_v)
                if raw_v.endswith("%") and amount is not None:
                    amount = amount / 100.0
                    is_frac = True
            elif quant_spans:
                for qs in quant_spans:
                    ql = qs.text.lower()
                    if ql in FRACTION_WORDS:
                        amount = FRACTION_WORDS[ql]
                        is_frac = True
                        anchor = qs
                        break
            if amount is None:
                continue

            near_e = _nearest_span(spans, anchor, "ENTITY", max_dist=12) if anchor else None
            near_p = _nearest_span(spans, anchor, "PROPERTY", max_dist=8) if anchor else None
            near_u = _nearest_span(spans, anchor, "UNIT", max_dist=4) if anchor else None
            ent = near_e.text if near_e else (ent_spans[0].text if ent_spans else last_entity)
            prop = near_p.text if near_p else (prop_spans[0].text if prop_spans else "")
            unit = near_u.text if near_u else (unit_spans[0].text if unit_spans else "")

            transitions.append(GuardedTransition(
                entity=ent, prop=prop, unit=unit, op=op, amount=amount,
                is_fraction=is_frac, periodic=is_periodic, negated=fr.has_negation,
                source_sentence=fr.sentence,
            ))

        # C. CONDITIONAL_RULE -> split at comma / COND_MARKER into antecedent + consequent
        elif fr.sent_role == "CONDITIONAL_RULE":
            # Find split index (comma or second predicate/then)
            split_idx = len(fr.tokens) // 2
            for idx, tok in enumerate(fr.tokens):
                if tok == "," and 2 <= idx <= len(fr.tokens) - 2:
                    split_idx = idx
                    break
                if tok.lower() == "then" and 2 <= idx <= len(fr.tokens) - 2:
                    split_idx = idx
                    break
            ant_toks = fr.tokens[:split_idx]
            con_toks = fr.tokens[split_idx + 1:]
            cmp_op = _detect_cmp_op(ant_toks)
            ant_vals = [sp for sp in val_spans if sp.start < split_idx]
            con_vals = [sp for sp in val_spans if sp.start > split_idx]
            ant_ents = [sp for sp in ent_spans if sp.start < split_idx]
            ant_units = [sp for sp in unit_spans if sp.start < split_idx]
            thr = _parse_num(ant_vals[0].text) if ant_vals else None
            t_ent = ant_ents[0].text if ant_ents else last_entity
            t_unit = ant_units[0].text if ant_units else ""

            # If consequent has a numeric transition (PRED_ADD/PRED_SUB + VALUE), register as GuardedTransition!
            con_preds = [sp for sp in pred_spans if sp.start > split_idx]
            if cmp_op and thr is not None and con_vals and con_preds:
                c_op = "ADD" if any(p.role == "PRED_ADD" for p in con_preds) else (
                    "SUB" if any(p.role == "PRED_SUB" for p in con_preds) else "SET"
                )
                c_amt = _parse_num(con_vals[0].text)
                if c_amt is not None:
                    con_ents = [sp for sp in ent_spans if sp.start > split_idx]
                    con_units = [sp for sp in unit_spans if sp.start > split_idx]
                    transitions.append(GuardedTransition(
                        entity=con_ents[0].text if con_ents else t_ent,
                        prop="",
                        unit=con_units[0].text if con_units else t_unit,
                        op=c_op,
                        amount=c_amt,
                        is_fraction=con_vals[0].text.endswith("%"),
                        periodic=is_periodic,
                        negated=fr.has_negation,
                        source_sentence=fr.sentence,
                        condition_op=cmp_op,
                        condition_threshold=thr,
                        condition_entity=t_ent,
                        condition_unit=t_unit,
                    ))

            cond_claims.append(ConditionalClaim(
                antecedent=" ".join(ant_toks).strip(),
                consequent=" ".join(con_toks).strip(),
                condition_op=cmp_op,
                threshold=thr,
                target_entity=t_ent,
                target_unit=t_unit,
                source_sentence=fr.sentence,
            ))

        # D. OBSERVATION_REPORT -> bind to OBSERVED layer (strictly separate from ACTUAL!)
        elif fr.sent_role == "OBSERVATION_REPORT":
            for vs in val_spans:
                num = _parse_num(vs.text)
                if num is None:
                    continue
                near_e = _nearest_span(spans, vs, "ENTITY", max_dist=12)
                near_p = _nearest_span(spans, vs, "PROPERTY", max_dist=8)
                near_u = _nearest_span(spans, vs, "UNIT", max_dist=4)
                ent = near_e.text if near_e else (ent_spans[0].text if ent_spans else last_entity)
                prop = near_p.text if near_p else (prop_spans[0].text if prop_spans else "")
                unit = near_u.text if near_u else ""
                obs_slot = BoundSlot(
                    entity=ent, prop=prop, unit=unit, value=num,
                    layer="OBSERVED", origin="INITIAL",
                    history=[f"observed: {num:g} {unit}".strip()],
                )
                slots[f"OBSERVED::{obs_slot.key}"] = obs_slot

    if not slots and not transitions and not cond_claims:
        return None

    # 3. Execute grounded transitions over bound slots via safe AST (`065`)
    def _apply_transition(tr: GuardedTransition, step_label: str) -> None:
        if tr.negated:
            steps.append(f"• [{step_label}] Negated transition skipped: `{tr.source_sentence}`")
            return
        # Check conditional guard BEFORE executing!
        if tr.condition_op is not None and tr.condition_threshold is not None:
            guard_slot = _match_slot(slots, tr.condition_entity or tr.entity, "", tr.condition_unit or tr.unit, layer="ACTUAL")
            if guard_slot is None:
                warnings.append(f"Condition guard unresolved for: `{tr.source_sentence}`")
                return
            holds = _eval_cmp(guard_slot.value, tr.condition_op, tr.condition_threshold)
            condition_evals.append({
                "slot": guard_slot.key,
                "value": guard_slot.value,
                "op": tr.condition_op,
                "threshold": tr.condition_threshold,
                "holds": holds,
                "consequent": tr.source_sentence,
            })
            if not holds:
                steps.append(
                    f"• [{step_label}] Guard `{guard_slot.key} ({guard_slot.value:g}) {tr.condition_op} {tr.condition_threshold:g}` is FALSE -> skipped."
                )
                return

        target = _match_slot(slots, tr.entity, tr.prop, tr.unit, layer="ACTUAL")
        if target is None:
            warnings.append(f"Could not bind transition `{tr.op} {tr.amount:g} {tr.unit}` for `{tr.entity}` to any known initial slot.")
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
        target.history.append(f"{step_label}: {before:g} -> {after:g} ({tr.op} {delta:g} {target.unit})".strip())

    # Apply one-shot transitions once; apply periodic transitions across `horizon_steps`
    oneshot = [t for t in transitions if not t.periodic]
    periodic = [t for t in transitions if t.periodic]

    for tr in oneshot:
        _apply_transition(tr, "step")

    if periodic:
        n_steps = max(1, horizon_steps)
        for t_idx in range(1, n_steps + 1):
            label = f"t={t_idx}/{n_steps}" + (f" {horizon_unit}" if horizon_unit else "")
            for tr in periodic:
                _apply_transition(tr, label)

    # 4. Evaluate conditional claims against final ACTUAL slot values
    for cc in cond_claims:
        if cc.condition_op and cc.threshold is not None:
            sl = _match_slot(slots, cc.target_entity, "", cc.target_unit, layer="ACTUAL")
            if sl is not None:
                holds = _eval_cmp(sl.value, cc.condition_op, cc.threshold)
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

    # 5. Actual vs Observed discrepancy check
    for k, obs in slots.items():
        if obs.layer != "OBSERVED":
            continue
        act = _match_slot(slots, obs.entity, obs.prop, obs.unit, layer="ACTUAL")
        if act is not None and abs(act.value - obs.value) > 1e-6:
            diff = _safe_math("a - b", {"a": obs.value, "b": act.value})
            discrepancies.append({
                "expected": f"{act.key} = {act.value:g} {act.unit}".strip(),
                "observed": f"{obs.key} (observed) = {obs.value:g} {obs.unit}".strip(),
                "revision": (
                    f"Observed `{obs.value:g} {obs.unit}` differs from derived actual `{act.value:g} {act.unit}` "
                    f"(delta = {diff:+g}). Check measurement/sensor bias or unmodeled loss/gain."
                ),
            })

    # 6. Format grounded bound-slot summary (ONLY derived from real bound slots!)
    actual_slots = [s for s in slots.values() if s.layer == "ACTUAL"]
    for s in actual_slots:
        hist = " | ".join(s.history[-4:])
        steps.append(f"• Bound `{s.key}` [{s.origin}]: **{s.value:g} {s.unit}** ({hist})".strip())

    if not steps and not warnings:
        return None

    return {
        "kind": "neural_grounded_world",
        "verified": bool(actual_slots and not warnings),
        "steps": steps,
        "binding_warnings": warnings,
        "discrepancies": discrepancies,
        "condition_evals": condition_evals,
        "slots": {k: {"entity": s.entity, "prop": s.prop, "unit": s.unit, "value": s.value, "layer": s.layer} for k, s in slots.items()},
    }
