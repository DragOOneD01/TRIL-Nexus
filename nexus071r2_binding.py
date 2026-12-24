"""NEXUS-071R2A: Compositional Semantic Binding & Grounded World-State Simulator.

Replaces single-scalar numeric accumulation with structured Entity-Property-Quantity-Unit-Time-Condition
bindings (100% native TRIL, zero domain-specific templates, zero hardcoded entities/periods/thresholds,
zero external LLMs, zero modifications to prior frozen versions):
  - Distinguishes: entity identity, property/unit identity, initial vs derived vs observed/reported
    state layers, temporal scope (`ONCE` vs `REPEATED_PER_PERIOD`), and conditional guards (`If <cond>, ...`).
  - A modifier ONLY affects its semantically bound `(entity, prop)` — never an unrelated accumulator!
  - Conditional transitions NEVER execute until their condition is evaluated against the current bound state!
  - Repeated periodic processes simulate `t = 1..T` sequentially, re-evaluating conditions at every period!
  - Compares derived state against observed/reported state on matching `(entity, prop)` only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import re
from typing import Any

import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus070c_recovery as rec70c

FRAC_MAP: dict[str, float] = {
    "half": 0.5,
    "a half": 0.5,
    "one-half": 0.5,
    "quarter": 0.25,
    "a quarter": 0.25,
    "one-quarter": 0.25,
    "third": 1.0 / 3.0,
    "a third": 1.0 / 3.0,
    "one-third": 1.0 / 3.0,
    "fifth": 0.2,
    "tenth": 0.1,
}

TIME_UNITS = {"second", "seconds", "sec", "secs", "s", "minute", "minutes", "min", "mins", "hour", "hours", "hr", "hrs", "h", "day", "days", "week", "weeks", "month", "months", "year", "years", "cycle", "cycles", "round", "rounds", "turn", "turns"}

ADD_VERBS_RE = re.compile(
    r"\b(?:adds?|added|gains?|gained|receives?|received|buys?|bought|harvests?|harvested|"
    r"produces?|produced|delivers?|delivered|increases?\s+by|increased\s+by|refills?|fills?|deposits?|earns?|grows?\s+by|restocks?)\b",
    re.I,
)
SUB_VERBS_RE = re.compile(
    r"\b(?:sells?|sold|ships?|shipped|removes?|removed|loses?|lost|uses?|used|consumes?|consumed|"
    r"spends?|spent|drains?|drained|gives?\s+away|spoils?|spoiled|damaged|wastes?|wasted|"
    r"decreases?\s+by|decreased\s+by|withdraws?|discards?|exports?|pays?|transfers?\s+out)\b",
    re.I,
)
OBS_VERBS_RE = re.compile(
    r"\b(?:counted|recorded|observed|measured|reports?|reported|shows?|showed|reads?|lists?|audit(?:ed)?\s+shows?)\b",
    re.I,
)
REPEATED_RE = re.compile(
    r"\b(?:each|every|per)\s+(second|minute|hour|day|week|month|year|cycle|round|turn)\b|/\s*(s|sec|min|hr|h|day|week|month)\b",
    re.I,
)
DURATION_RE = re.compile(
    r"\b(?:after|for|over|during|in)\s+(\d+)\s+(seconds?|minutes?|hours?|days?|weeks?|months?|years?|cycles?|rounds?|turns?)\b",
    re.I,
)
COND_CMP_RE = re.compile(
    r"\b(?:falls?\s+below|drops?\s+below|is\s+below|below|under|less\s+than|fewer\s+than|"
    r"rises?\s+above|exceeds?|is\s+above|above|over|more\s+than|greater\s+than|"
    r"at\s+least|at\s+most)\s+(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?",
    re.I,
)

# Extracts `<Entity/Subject> (has|starts with|contains|holds|stores|begins with) <N> <unit/prop>`
INIT_BIND_RE = re.compile(
    r"(?:(?:the|a|an)\s+)?([A-Za-z][A-Za-z0-9_\-]{1,20}(?:\s+[A-Za-z][A-Za-z0-9_\-]{1,16})?)\s+"
    r"(?:initially\s+)?(?:starts?\s+with|begins?\s+with|has|contains?|holds?|stores?)\s+"
    r"(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$][A-Za-z0-9_\-]{0,18})?(?:\s+of\s+([A-Za-z][A-Za-z0-9_\-]{1,18}))?",
    re.I,
)


def _norm_unit(u: str) -> str:
    s = u.strip().lower()
    if s.endswith("ies") and len(s) > 4:
        return s[:-3] + "y"
    if s.endswith("es") and len(s) > 4 and s not in ("litres", "boxes", "crates", "aches"):
        return s[:-1]
    if s.endswith("s") and len(s) > 2 and s not in ("ms", "hz", "khz", "gas", "glass"):
        return s[:-1]
    return s


def _safe_eval(expr: str, env: dict[str, float]) -> float:
    tree, _, err = acq65.parse_safe_math_ast(expr)
    if tree is None or err is not None:
        raise ValueError(f"Unsafe AST expr `{expr}`: {err}")
    return round(acq65.eval_safe_math_ast(tree, env), 6)


@dataclass
class BoundSlot:
    entity: str
    prop: str
    unit: str
    initial_value: float
    current_value: float
    source_sentence: str
    observed_value: float | None = None
    observed_sentence: str = ""

    def key(self) -> str:
        return f"{self.entity}.{self.prop}"


@dataclass
class BoundCondition:
    comparator: str  # "<", "<=", ">", ">="
    threshold: float
    unit: str
    raw_clause: str

    def evaluate(self, val: float) -> bool:
        if self.comparator == "<":
            return val < self.threshold
        if self.comparator == "<=":
            return val <= self.threshold
        if self.comparator == ">":
            return val > self.threshold
        return val >= self.threshold


@dataclass
class BoundTransition:
    target_hint_entity: str
    target_hint_unit: str
    op: str  # "ADD" | "SUB"
    operand_kind: str  # "ABSOLUTE" | "PERCENT" | "FRACTION"
    operand_val: float
    temporal_scope: str  # "ONCE" | "REPEATED_PER_PERIOD"
    condition: BoundCondition | None
    raw_clause: str


@dataclass
class SemanticWorldResult:
    slots: dict[str, BoundSlot]
    steps: list[str]
    condition_evals: list[dict[str, Any]]
    discrepancies: list[dict[str, Any]]
    binding_warnings: list[str]
    verified: bool


def _parse_condition(clause: str) -> BoundCondition | None:
    m = COND_CMP_RE.search(clause)
    if not m:
        return None
    w = m.group(0).lower()
    th = float(m.group(1))
    u = _norm_unit(m.group(2) or "")
    if "at most" in w:
        cmp_op = "<="
    elif "at least" in w:
        cmp_op = ">="
    elif any(k in w for k in ("below", "under", "less", "fewer")):
        cmp_op = "<"
    else:
        cmp_op = ">"
    return BoundCondition(comparator=cmp_op, threshold=th, unit=u, raw_clause=clause.strip())


def _resolve_target_slot(
    slots: dict[str, BoundSlot],
    hint_text: str,
    hint_unit: str,
) -> tuple[BoundSlot | None, str | None]:
    """Bind a transition/observation strictly to its matching `(entity, prop/unit)` slot (NO blind smashing!)."""
    if not slots:
        return None, "no_bound_slots"
    h_low = hint_text.lower()
    h_u = _norm_unit(hint_unit)

    # 1. Exact entity + unit match
    exact = [
        sl for sl in slots.values()
        if (sl.entity.lower() in h_low) and (not h_u or sl.unit == h_u or sl.prop == h_u)
    ]
    if len(exact) == 1:
        return exact[0], None

    # 2. Unique unit/property match (e.g. `liters` matches the unique `liters` slot even if entity pronoun is omitted)
    if h_u:
        by_u = [sl for sl in slots.values() if sl.unit == h_u or sl.prop == h_u]
        if len(by_u) == 1:
            return by_u[0], None
        if len(by_u) > 1:
            # Disambiguate by entity token overlap
            scored = [(sum(1 for t in sl.entity.lower().split() if t in h_low), sl) for sl in by_u]
            scored.sort(key=lambda x: -x[0])
            if scored[0][0] > scored[1][0]:
                return scored[0][1], None
            return None, f"ambiguous_unit_binding:{h_u} matches {[s.key() for s in by_u]}"

    # 3. Unique entity match
    by_e = [sl for sl in slots.values() if sl.entity.lower() in h_low]
    if len(by_e) == 1:
        return by_e[0], None

    # 4. Only if there is genuinely a single slot in the entire world
    if len(slots) == 1:
        return next(iter(slots.values())), None

    return None, f"unresolved_binding_for:`{hint_text[:50]}`"


def build_and_simulate_semantic_world(
    raw: str,
    sentences: list[str],
    wm_store: binder55.WorkingMemoryStore,
) -> dict[str, Any] | None:
    """Grounded compositional quantitative execution (replaces single-scalar accumulator!)."""
    # A. Verified specialized part-whole & working-memory bindings (`055`)
    pw = binder55.solve_part_whole_quantitative(raw)
    if pw is not None:
        return {"kind": "part_whole_grounded", "verified": True, "steps": [pw["answer"]], "discrepancies": [], "derived": pw}

    wm_ing = None
    for s in sentences:
        if not s.endswith("?"):
            ri = wm_store.ingest_if_premise(s)
            if ri is not None:
                wm_ing = ri
    wm_ans = wm_store.try_answer_followup(raw)
    if wm_ans is not None:
        return {"kind": "working_memory_grounded", "verified": True, "steps": [wm_ans["answer"]], "discrepancies": [], "derived": wm_ans}
    if wm_ing is not None and "?" not in raw:
        return {"kind": "working_memory_bound", "verified": True, "steps": [wm_ing.get("answer", str(wm_ing))], "discrepancies": [], "derived": wm_ing}

    # B. Extract Initial Bound `(Entity, Property/Unit)` Slots
    slots: dict[str, BoundSlot] = {}
    for s in sentences:
        if s.endswith("?") or rec70c.META_CONSTRAINT_RE.match(s):
            continue
        if OBS_VERBS_RE.search(s) and not re.search(r"\b(?:starts?\s+with|initially\s+has|begins?\s+with)\b", s, re.I):
            continue
        for m in INIT_BIND_RE.finditer(s):
            ent = m.group(1).strip()
            val = float(m.group(2))
            u_raw = (m.group(3) or "").strip()
            of_item = (m.group(4) or "").strip()
            if _norm_unit(u_raw) in TIME_UNITS:
                continue
            unit = _norm_unit(u_raw or of_item or "unit")
            prop = _norm_unit(of_item or u_raw or "quantity")
            sl = BoundSlot(entity=ent, prop=prop, unit=unit, initial_value=val, current_value=val, source_sentence=s)
            slots[sl.key()] = sl

    if not slots:
        return None

    # C. Extract Global Duration for Repeated Periods (if present)
    duration_periods = 0
    duration_unit = ""
    m_dur = DURATION_RE.search(raw)
    if m_dur:
        duration_periods = int(m_dur.group(1))
        duration_unit = _norm_unit(m_dur.group(2))

    # D. Extract Bound Transitions (respecting conditional guards & temporal scope) AND Observed/Reported Values
    transitions: list[BoundTransition] = []
    cond_only_checks: list[tuple[BoundCondition, str, str]] = []
    binding_warnings: list[str] = []

    for s in sentences:
        if s.endswith("?") or rec70c.META_CONSTRAINT_RE.match(s):
            continue

        # D1. Conditional sentence: `If <ant>, <cons>` — NEVER execute `<cons>` without evaluating `<ant>`!
        m_if = rec70c.IF_COND_SENT_RE.search(s)
        if m_if:
            ant, cons = m_if.group(1).strip(), m_if.group(2).strip()
            bcond = _parse_condition(ant)
            if bcond is not None:
                # Check if consequent is a numeric transition or a non-numeric state/alarm trigger
                is_add = bool(ADD_VERBS_RE.search(cons))
                is_sub = bool(SUB_VERBS_RE.search(cons))
                m_cnum = re.search(r"(\d+(?:\.\d+)?)\s*(%|percent|[A-Za-z]+)?", cons, re.I)
                if (is_add or is_sub) and m_cnum:
                    op = "SUB" if (is_sub and not is_add) else "ADD"
                    u_tok = (m_cnum.group(2) or "").strip()
                    kind = "PERCENT" if u_tok.lower() in ("%", "percent") else "ABSOLUTE"
                    scope = "REPEATED_PER_PERIOD" if REPEATED_RE.search(s) else "ONCE"
                    transitions.append(BoundTransition(cons, "" if kind == "PERCENT" else u_tok, op, kind, float(m_cnum.group(1)), scope, bcond, s))
                else:
                    cond_only_checks.append((bcond, cons, s))
                continue

        # D2. Observed / Reported measurement (stored in OBSERVED_REPORTED layer, NEVER added to ACTUAL!)
        if OBS_VERBS_RE.search(s):
            m_obs = re.search(
                r"(?:counted|recorded|observed|measured|reports?|reported|shows?|showed|reads?)\s+(?:only\s+)?(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?",
                s,
                re.I,
            )
            if m_obs:
                obs_v = float(m_obs.group(1))
                obs_u = (m_obs.group(2) or "").strip()
                sl, err = _resolve_target_slot(slots, s, obs_u)
                if sl is not None:
                    sl.observed_value = obs_v
                    sl.observed_sentence = s
                elif err:
                    binding_warnings.append(f"Observation binding warning: {err}")
                continue

        # D3. Unconditional state transitions (split compound clauses cleanly)
        sub_clauses = re.split(r"(?:;|,\s*(?:and|then|while|but)?\s*|\b(?:and|while)\s+)", s, flags=re.I)
        for cl in sub_clauses:
            cl_s = cl.strip()
            if not cl_s or INIT_BIND_RE.search(cl_s):
                continue
            is_add = bool(ADD_VERBS_RE.search(cl_s))
            is_sub = bool(SUB_VERBS_RE.search(cl_s))
            if not (is_add or is_sub):
                continue
            op = "SUB" if (is_sub and not is_add) else "ADD"
            scope = "REPEATED_PER_PERIOD" if REPEATED_RE.search(cl_s) else "ONCE"

            # Percentage delta
            m_pct = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent)\b", cl_s, re.I)
            if m_pct:
                transitions.append(BoundTransition(cl_s, "", op, "PERCENT", float(m_pct.group(1)), scope, None, cl_s))
                continue

            # Fraction word
            f_hit = next(((fw, fv) for fw, fv in FRAC_MAP.items() if re.search(rf"\b{re.escape(fw)}\b", cl_s, re.I)), None)
            if f_hit is not None:
                transitions.append(BoundTransition(cl_s, "", op, "FRACTION", f_hit[1], scope, None, cl_s))
                continue

            # Explicit quantity + unit (ignoring bare time durations!)
            m_q = re.search(r"(\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)?", cl_s)
            if m_q:
                u_tok = (m_q.group(2) or "").strip()
                if _norm_unit(u_tok) in TIME_UNITS:
                    continue
                transitions.append(BoundTransition(cl_s, u_tok, op, "ABSOLUTE", float(m_q.group(1)), scope, None, cl_s))

    if not transitions and not cond_only_checks:
        return None

    # E. Simulate Grounded World State (Period-by-Period for REPEATED, then ONCE, checking conditions before firing!)
    steps: list[str] = [
        "Initial grounded bindings: " + ", ".join(f"`{sl.key()} = {sl.initial_value:g} {sl.unit}`" for sl in slots.values()) + "."
    ]

    def _apply_one(tr: BoundTransition, tag: str) -> None:
        sl, err = _resolve_target_slot(slots, tr.target_hint_entity, tr.target_hint_unit)
        if sl is None:
            binding_warnings.append(f"Skipped ungrounded transition `{tr.raw_clause[:50]}` ({err}).")
            return
        if tr.condition is not None:
            cond_ok = tr.condition.evaluate(sl.current_value)
            if not cond_ok:
                steps.append(f"[{tag}] Condition `{tr.condition.raw_clause}` on `{sl.key()}={sl.current_value:g}` is **FALSE** → transition skipped.")
                return
            steps.append(f"[{tag}] Condition `{tr.condition.raw_clause}` on `{sl.key()}={sl.current_value:g}` is **TRUE** → applying.")

        sign = -1.0 if tr.op == "SUB" else 1.0
        sym = "-" if sign < 0 else "+"
        if tr.operand_kind == "PERCENT":
            delta = _safe_eval(f"x * ({tr.operand_val} / 100)", {"x": sl.current_value})
            new_v = _safe_eval(f"x + ({sign}) * d", {"x": sl.current_value, "d": delta})
            steps.append(f"[{tag}] `{sl.key()}`: `{sl.current_value:g} {sym} {tr.operand_val:g}% ({delta:g})` = **`{new_v:g} {sl.unit}`**.")
        elif tr.operand_kind == "FRACTION":
            delta = _safe_eval(f"x * {tr.operand_val}", {"x": sl.current_value})
            new_v = _safe_eval(f"x + ({sign}) * d", {"x": sl.current_value, "d": delta})
            steps.append(f"[{tag}] `{sl.key()}`: `{sl.current_value:g} {sym} {tr.operand_val:g}*x ({delta:g})` = **`{new_v:g} {sl.unit}`**.")
        else:
            new_v = _safe_eval(f"x + ({sign}) * d", {"x": sl.current_value, "d": tr.operand_val})
            steps.append(f"[{tag}] `{sl.key()}`: `{sl.current_value:g} {sym} {tr.operand_val:g}` = **`{new_v:g} {sl.unit}`**.")
        sl.current_value = new_v

    repeated_trs = [t for t in transitions if t.temporal_scope == "REPEATED_PER_PERIOD"]
    cond_trs = [t for t in transitions if t.temporal_scope == "ONCE" and t.condition is not None]
    once_uncond_trs = [t for t in transitions if t.temporal_scope == "ONCE" and t.condition is None]

    if repeated_trs and duration_periods > 0:
        bounded_t = min(duration_periods, 365)
        for t_step in range(1, bounded_t + 1):
            for tr in repeated_trs:
                _apply_one(tr, f"{duration_unit or 'period'} {t_step}")
            # Conditional invariants apply at every period when periodic dynamics are active!
            for tr in cond_trs:
                _apply_one(tr, f"{duration_unit or 'period'} {t_step} cond")
    else:
        for tr in repeated_trs:
            _apply_one(tr, "per-period")
        for tr in cond_trs:
            _apply_one(tr, "cond")

    for tr in once_uncond_trs:
        _apply_one(tr, "event")

    # F. Evaluate Conditional State Checks (`cond_only_checks`) Against Final Bound Slots
    cond_evals: list[dict[str, Any]] = []
    for bcond, cons_txt, raw_s in cond_only_checks:
        sl, err = _resolve_target_slot(slots, bcond.raw_clause, bcond.unit)
        if sl is not None:
            holds = bcond.evaluate(sl.current_value)
            cond_evals.append({"slot": sl.key(), "value": sl.current_value, "condition": bcond.raw_clause, "holds": holds, "consequent": cons_txt})
            steps.append(
                f"Grounded condition check on `{sl.key()} = {sl.current_value:g} {sl.unit}`: "
                f"`{bcond.raw_clause}` is **{'TRUE' if holds else 'FALSE'}** → `{cons_txt}` is **{'TRUE' if holds else 'FALSE'}**."
            )

    # G. Compare DERIVED State vs OBSERVED_REPORTED State on Matching Slots Only!
    discrepancies: list[dict[str, Any]] = []
    for sl in slots.values():
        if sl.observed_value is not None and abs(sl.observed_value - sl.current_value) > 1e-6:
            diff = round(sl.observed_value - sl.current_value, 6)
            discrepancies.append({
                "slot": sl.key(),
                "derived": sl.current_value,
                "observed": sl.observed_value,
                "discrepancy": diff,
                "revision": (
                    f"Bound slot `{sl.key()}` derived `{sl.current_value:g} {sl.unit}` contradicts "
                    f"observed/reported `{sl.observed_value:g} {sl.unit}` (discrepancy=`{diff:+g}`). "
                    f"Revise initial assumption (unrecorded change, counting error, or misstated parameter on `{sl.key()}`)."
                ),
            })

    # Final grounded state summary
    steps.append(
        "Final grounded state: " + ", ".join(f"**`{sl.key()} = {sl.current_value:g} {sl.unit}`**" for sl in slots.values()) + "."
    )

    return {
        "kind": "compositional_bound_world",
        "verified": len(binding_warnings) == 0,
        "slots": {k: {"initial": sl.initial_value, "final": sl.current_value, "unit": sl.unit, "observed": sl.observed_value} for k, sl in slots.items()},
        "condition_evals": cond_evals,
        "discrepancies": discrepancies,
        "binding_warnings": binding_warnings,
        "steps": steps,
    }
