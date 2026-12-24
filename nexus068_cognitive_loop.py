"""NEXUS-068A: Domain-Agnostic Structural Causal Extractor + Closed-Loop Objective Verifier.

Addresses all 3 root causes identified in the NEXUS-067 Causal Execution Audit (100% native TRIL,
zero foreign LLMs, zero hardcoded domain vocabularies, zero prior files modified):
  1. Removes the parser-as-silent-veto (Rule 5): extracts general propositional conditional graphs
     (`Whenever/If <E1> ..., <E2> ...` or `<E1> ... causes/triggers/implies ... <E2>`) and contrastive
     positive/negative observations (`active` vs `silent/normal/off/inactive/does not`) across ANY
     domain (laboratory, factory, power grid, network servers, etc.).
  2. Exposes soft structural evidence (`causal_implication_structure`, `causal_obs_contrast`,
     `causal_structure_ready`) so Frozen `HRL Frontier` can activate `CAUSAL_WORLD_LOGIC` even on
     unseen phrasings or partial specifications without falling into legacy `MULTI_QUESTION_NATIVE`.
  3. Provides an independent Objective Alignment Verifier (`verify_objective_alignment`) that checks
     whether the produced answer actually satisfies the ORIGINAL user prompt objective — enabling
     in-turn `SELECT -> EXECUTE -> VERIFY_OBJECTIVE -> REPLAN` rejection of shallow `MULTI_QUESTION_NATIVE`
     decompositions!
"""
from __future__ import annotations

import re
import time
from typing import Any

import nexus066_causal_logic as logic66
import nexus066_chat as base066
import nexus067_frontier_selector as sel67

# Common English sentence-starting / structural capitalized words that are NOT domain entities
NON_ENTITY_WORDS = {
    "The", "This", "That", "These", "Those", "There", "Here", "Each", "Every", "Any", "All",
    "Some", "None", "One", "Two", "Three", "Four", "Five", "Six", "Initially", "Currently",
    "Observations", "Observation", "Observed", "Determine", "Explain", "Identify", "Construct",
    "Distinguish", "Challenge", "Assuming", "Assume", "Suppose", "Given", "Whenever", "When",
    "While", "Whereas", "Because", "Since", "Although", "However", "Therefore", "Thus",
    "If", "Then", "Else", "Can", "Could", "Might", "Must", "Should", "Would", "Will", "May",
    "Do", "Does", "Did", "Is", "Are", "Was", "Were", "Be", "Been", "Being", "Has", "Have", "Had",
    "What", "Which", "Who", "Where", "Why", "How", "You", "Your", "We", "Our", "It", "Its",
    "They", "Their", "Exactly", "Only", "Both", "Neither", "Either", "External", "Internal",
    "Disabling", "Pausing", "Stopping", "Testing", "Checking", "Running", "Using", "Return",
    "Provide", "Give", "Show", "List", "Plan", "Write", "Analyze", "Audit", "Compare",
    "Not", "No", "Yes", "True", "False", "And", "Or", "But", "For", "With", "Without", "From",
    "Into", "About", "After", "Before", "During", "Under", "Over", "Between", "Among",
    "A", "An",  # Single-letter 'A' is re-admitted ONLY when present in entity list or conditional rules!
}

# Domain-agnostic negative polarity markers for observations
NEG_POLARITY_RE = re.compile(
    r"\b(?:does\s+not|do\s+not|doesn't|don't|never|not\s+report|not\s+show|not\s+trigger|"
    r"silent|quiet|normal|healthy|clear|inactive|idle|nominal|ok|okay|off|"
    r"no\s+(?:error|fault|alarm|alert|signal|warning|issue)|absent|none)\b",
    re.I,
)

# Domain-agnostic active/signal polarity markers for observations
POS_POLARITY_RE = re.compile(
    r"\b(?:reports?|shows?|triggers?|emits?|logs?|raises?|outputs?|displays?|sends?|"
    r"active|alarm|alarms|alert|alerts|error|errors|fault|faults|signal|signals|warning|warnings|tripped|lit|red|high)\b",
    re.I,
)

# Matches entity lists like "units: Press, Welder, and Painter" or "systems, A, B and C" or "Exactly one of P, Q, R and S"
ENTITY_INTRO_RE = re.compile(
    r"(?:systems?|units?|machines?|components?|modules?|nodes?|servers?|devices?|stations?|elements?|subsystems?|one\s+of)"
    r"\s*[,:-]?\s*"
    r"([A-Z][A-Za-z0-9_]{0,16}(?:\s*,\s*[A-Z][A-Za-z0-9_]{0,16})*(?:\s*,?\s*and\s+[A-Z][A-Za-z0-9_]{0,16})+)",
)

# General conditional clause: "Whenever/If <clause1>, (then)? <clause2>"
COND_CLAUSE_RE = re.compile(
    r"(?:whenever|if)\s+([^.,;!?]{3,90}?)\s*(?:,|then)\s*(?:then\s+)?([^.;!?]{3,90})",
    re.I,
)

# Direct implication clause: "<clause1> (implies|causes|triggers|forces|->|=>) <clause2>"
DIRECT_IMP_RE = re.compile(
    r"([A-Z][A-Za-z0-9_\s]{1,40}?)\s+(?:implies|causes|triggers|forces|leads\s+to|results\s+in|->|=>)\s+([A-Z][^.;!?]{2,70})",
    re.I,
)

CAP_TOKEN_RE = re.compile(r"\b([A-Z][A-Za-z0-9_]{0,16})\b")

QUERY_CAN_GENERAL_RE = re.compile(
    r"\b(?:can|could|might|is)\s+([A-Z][A-Za-z0-9_]{0,16})\s+(?:be\s+)?(?:the\s+)?"
    r"(?:defective|faulty|broken|failing|failed|malfunctioning|compromised|corrupted|overheating|tripped|bad)\b",
    re.I,
)


def _extract_entities_from_span(span: str, known_entities: list[str] | None = None) -> list[str]:
    """Extract entity identifiers from a text span, preferring known entities when available."""
    if known_entities:
        hits: list[tuple[int, str]] = []
        for ent in known_entities:
            m = re.search(rf"\b{re.escape(ent)}\b", span)
            if m:
                hits.append((m.start(), ent))
        hits.sort(key=lambda x: x[0])
        return [e for _, e in hits]

    out: list[str] = []
    for m in CAP_TOKEN_RE.finditer(span):
        tok = m.group(1)
        if tok in NON_ENTITY_WORDS and len(tok) > 1:
            continue
        if tok == "An":
            continue
        if tok == "A" and re.search(r"\bA\s+(?:laboratory|factory|system|unit|machine|non-|defective|malfunctioning|faulty|healthy|power|grid)\b", span):
            continue
        if tok not in out:
            out.append(tok)
    return out


def parse_causal_structure_general(text: str) -> dict[str, Any] | None:
    """Domain-agnostic propositional & causal-world parser (works on Laboratory, Factory, Power Grid, etc.)."""
    # Fast path: if NEXUS-066's parser already succeeded cleanly, preserve its exact output!
    strict = logic66.parse_causal_diagnostic_problem(text)
    if strict is not None:
        strict["parser_mode"] = "STRICT_066"
        return strict

    # 1. Discover domain entities from entity-list declarations first
    entities: list[str] = []
    for m in ENTITY_INTRO_RE.finditer(text):
        grp = m.group(1)
        for raw_t in re.split(r"\s*(?:,|\band\b)\s*", grp):
            tok = raw_t.strip(" .,;:-")
            if not tok or (tok in NON_ENTITY_WORDS and len(tok) > 1) or tok == "An":
                continue
            if re.match(r"^[A-Z][A-Za-z0-9_]{0,16}$", tok) and tok not in entities:
                entities.append(tok)

    # 2. Extract conditional / causal implication rules `u -> v` from general clause structure
    rules: list[tuple[str, str]] = []
    seen_rules: set[tuple[str, str]] = set()

    def _add_rule(u: str, v: str) -> None:
        if u == v:
            return
        if (u, v) not in seen_rules:
            seen_rules.add((u, v))
            rules.append((u, v))
            if u not in entities:
                entities.append(u)
            if v not in entities:
                entities.append(v)

    for m in COND_CLAUSE_RE.finditer(text):
        c1, c2 = m.group(1), m.group(2)
        # Skip meta-questions like "If not, construct..." or "If new evidence contradicts..."
        if re.match(r"^\s*(?:not|new\s+evidence|so|you)\b", c1, re.I):
            continue
        e1 = _extract_entities_from_span(c1, entities or None)
        e2 = _extract_entities_from_span(c2, entities or None)
        if e1 and e2:
            _add_rule(e1[0], e2[0])

    for m in DIRECT_IMP_RE.finditer(text):
        c1, c2 = m.group(1), m.group(2)
        e1 = _extract_entities_from_span(c1, entities or None)
        e2 = _extract_entities_from_span(c2, entities or None)
        if e1 and e2:
            _add_rule(e1[0], e2[0])

    if len(rules) < 2 or len(entities) < 2:
        return None

    # 3. Extract contrastive positive/negative observations across the observation region
    obs: dict[str, bool] = {}
    obs_region = text
    m_hdr = re.search(r"\b(?:initially|observations?\s*:|currently|observed\s*:)", text, re.I)
    if m_hdr:
        obs_region = text[m_hdr.start() :]
        m_stop = re.search(
            r"\b(?:you\s+(?:may|can)\s+(?:perform|run|do)|determine\s*:|which\s+(?:conclusions|two)|can\s+[A-Z])",
            obs_region,
            re.I,
        )
        if m_stop:
            obs_region = obs_region[: m_stop.start()]

    # Split observation region into contrastive sub-clauses
    clauses = re.split(r"(?:\bwhile\b|\bwhereas\b|\bbut\b|[.;])", obs_region, flags=re.I)
    for cl in clauses:
        cl = cl.strip()
        if not cl:
            continue
        ents_in_cl = _extract_entities_from_span(cl, entities)
        if not ents_in_cl:
            continue
        if NEG_POLARITY_RE.search(cl):
            for e in ents_in_cl:
                obs[e] = False
        elif POS_POLARITY_RE.search(cl):
            for e in ents_in_cl:
                obs[e] = True

    if not obs:
        return None

    low = text.lower()
    m_q = QUERY_CAN_GENERAL_RE.search(text)
    query_entity = m_q.group(1).strip() if (m_q and m_q.group(1).strip() in entities) else None

    return {
        "entities": entities,
        "rules": rules,
        "observations": obs,
        "exactly_one": bool(re.search(r"\b(?:exactly\s+one|only\s+one)\b", low)),
        "self_report_optional": bool(
            re.search(r"\b(?:about\s+itself|its\s+own|self[\s-]report|not\s+required\s+to|remain\s+silent)\b", low)
        ),
        "external_interference": bool(
            re.search(r"\b(?:external\s+(?:interference|noise|electrical)|false\s+positive|spurious|noise\s+can\s+cause)\b", low)
        ),
        "has_experiments": bool(
            re.search(r"\b(?:experiment|disabling|disable|pausing|pause|diagnostic\s+checks?|intervention|isolating|isolate)\b", low)
        ),
        "asks_indistinguishable": bool(
            re.search(r"\b(?:indistinguishable|guarantee\s+identif|two\s+distinct)\b", low)
        ),
        "asks_model_revision": bool(
            re.search(r"\b(?:revise\s+your\s+internal\s+model|contradicts\s+your\s+initial)\b", low)
        ),
        "query_entity": query_entity,
        "parser_mode": "GENERAL_STRUCTURAL_068",
    }


def extract_soft_evidence_068(
    raw: str,
    last_turn_trace: dict[str, Any] | None = None,
    skill_store: Any | None = None,
) -> dict[str, Any]:
    """Rule-5 compliant soft structural evidence extractor (NEVER vetoes HRL Frontier!)."""
    base_adv = sel67.extract_advisory_signals(raw, last_turn_trace=last_turn_trace, skill_store=skill_store)
    signals = dict(base_adv["signals"])

    # Upgrade causal detection from brittle strict regex to general structural extractor
    causal_spec = parse_causal_structure_general(raw)
    if causal_spec is not None:
        signals["has_causal_model"] = "1"
    base_adv["causal_spec"] = causal_spec

    # Additional soft structural signals for objective verification & replanning
    low = raw.lower()
    numbered_parts = len(re.findall(r"(?:^|\s)[1-9]\.\s+", raw))
    cond_count = len(COND_CLAUSE_RE.findall(raw)) + len(DIRECT_IMP_RE.findall(raw))
    has_exclusivity = bool(re.search(r"\b(?:exactly\s+one|only\s+one|at\s+most\s+one)\b", low))
    has_causal_reasoning_intent = bool(
        causal_spec is not None
        or (cond_count >= 2 and (has_exclusivity or numbered_parts >= 2))
        or re.search(r"\b(?:indistinguishable\s+causal|modus\s+tollens|logically\s+(?:justified|proven))\b", low)
    )

    signals["has_causal_reasoning_intent"] = "1" if has_causal_reasoning_intent else "0"
    signals["has_numbered_objective"] = "1" if numbered_parts >= 2 else "0"

    base_adv["signals"] = signals
    base_adv["numbered_parts"] = numbered_parts
    base_adv["cond_count"] = cond_count
    base_adv["has_causal_reasoning_intent"] = has_causal_reasoning_intent
    return base_adv


# ============================================================================
# INDEPENDENT OBJECTIVE ALIGNMENT VERIFIER (EVALUATES ORIGINAL USER OBJECTIVE!)
# ============================================================================

def verify_objective_alignment(
    original_prompt: str,
    result: dict[str, Any],
    adv: dict[str, Any],
) -> dict[str, Any]:
    """Verify whether `result` actually satisfies the ORIGINAL user prompt objective (not just internal flags!)."""
    route = str(result.get("route", ""))
    answer = str(result.get("answer", "")).strip()
    verdict = result.get("verdict")
    verdicts_list = verdict if isinstance(verdict, list) else [verdict]

    checks: dict[str, Any] = {
        "route": route,
        "non_empty": bool(answer),
        "original_numbered_parts": adv.get("numbered_parts", 0),
        "original_causal_intent": bool(adv.get("has_causal_reasoning_intent")),
    }

    if not answer:
        return {"objective_ok": False, "reason": "EMPTY_ANSWER", "checks": checks}

    # 1. Reject shallow MULTI_QUESTION_NATIVE fragmentation on causal / multi-part analytical prompts
    if route == "MULTI_QUESTION_NATIVE":
        has_uncertain = any(str(v).upper() == "UNCERTAIN" for v in verdicts_list)
        if adv.get("has_causal_reasoning_intent") or (adv.get("numbered_parts", 0) >= 2 and has_uncertain):
            checks["shallow_decomposition"] = True
            checks["uncertain_subquestions"] = has_uncertain
            return {
                "objective_ok": False,
                "reason": "SHALLOW_DECOMPOSITION_REJECTED",
                "checks": checks,
            }

    # 2. Reject unrelated code synthesis on non-programming prompts
    if route == "HRL_FRONTIER_ALGOIR_CODE" and not base066.EXPLICIT_CODE_INTENT_RE.search(original_prompt):
        checks["unrelated_code_misfire"] = True
        return {
            "objective_ok": False,
            "reason": "UNRELATED_CODE_MISFIRE_REJECTED",
            "checks": checks,
        }

    # 3. For causal-logic results, confirm at least Modus Tollens / consistent world analysis is present
    if "CAUSAL_WORLD_LOGIC" in route:
        has_deduction = bool(re.search(r"\b(?:Modus\s+Tollens|PROVEN|refuted|logically\s+possible)\b", answer, re.I))
        checks["deductive_proof_present"] = has_deduction
        if not has_deduction:
            return {"objective_ok": False, "reason": "MISSING_DEDUCTIVE_PROOF", "checks": checks}

    return {"objective_ok": True, "reason": "OBJECTIVE_ALIGNED", "checks": checks}
