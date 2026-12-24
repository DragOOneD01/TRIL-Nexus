"""NEXUS-070B Core: Objective Ledger + 5-State Epistemic Evidence + Restored NEXUS-021R1 HRL Contract Planner.

Restores Frozen `HRL Frontier` (`nexus006`/`007`/`009` + `nexus021r1.graph()`) as the central
cognitive authority over TRIL's native competencies (100% native TRIL, zero foreign LLMs, zero
prompt-specific fixes, zero new specialized reasoning engines, zero prior files modified):
  1. `ObjectiveLedger`:
       Preserves the immutable original prompt and extracts explicit & implicit objectives
       (numbered with or without leading spaces like `Determine:1.`/`?2.`, imperative clauses,
       and unnumbered questions) as REVISABLE hypotheses, distinguishing coverage from correctness.
  2. `EpistemicEvidence` (`POSITIVE`, `NEGATIVE`, `MISSING`, `PARSER_UNCERTAIN`, `UNSUPPORTED_REPRESENTATION`):
       Provides structured evidence to HRL without parser-as-veto. `MISSING` and `PARSER_UNCERTAIN`
       NEVER exclude a competence automatically!
  3. `ContractPlanner021R1`:
       Reuses `nexus021r1.graph()` directly over declarative state-producing contracts
       `(name, required_fields, produced_field)` with explicit 16-node Frontier capacity accounting
       and `failed`-set exclusion for autonomous in-turn replanning.
  4. `authorize_final_response()`:
       Single final-answer authority. No legacy executor (`MULTI_QUESTION_NATIVE`, `HRL_FRONTIER_ALGOIR_CODE`,
       etc.) may self-authorize its output; verified partial conclusions are preserved while unresolved
       objectives and representational gaps are reported explicitly.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import random
import re
import time
from typing import Any

import nexus021r1 as comp21
import nexus065_skill_acquisition as acq65
import nexus066_chat as base066
import nexus068_cognitive_loop as loop68
import nexus069_general_causal as scm69

FRONTIER_MAX_NODES = 16  # Hard architectural bound of Frozen HRL Frontier (`size in {6,8,12,16}`)
FRONTIER_MAX_PENDING_CONTRACTS = FRONTIER_MAX_NODES - 2  # Reserves `root` + `target`


# ============================================================================
# 1. FIVE-STATE EPISTEMIC EVIDENCE REPRESENTATION
# ============================================================================

class EpistemicState(str, Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    MISSING = "MISSING"
    PARSER_UNCERTAIN = "PARSER_UNCERTAIN"
    UNSUPPORTED_REPRESENTATION = "UNSUPPORTED_REPRESENTATION"


@dataclass
class EvidenceItem:
    key: str
    state: EpistemicState
    reason: str
    detail: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"key": self.key, "state": self.state.value, "reason": self.reason, "detail": self.detail}


# ============================================================================
# 2. OBJECTIVE LEDGER (PRESERVES ORIGINAL PROMPT & ALL EXPLICIT/IMPLICIT GOALS)
# ============================================================================

# Matches numbered objectives even with missing whitespace before digits (e.g. `Determine:1.`, `?2.`, `.3.`, `1) `)
NUMBERED_ITEM_SPLIT_RE = re.compile(r"(?:(?<=^)|(?<=[\s:?.!;\-]))([1-9])\s*[.)]\s+")

IMPERATIVE_GOAL_RE = re.compile(
    r"\b(?:determine|construct|design|explain|identify|prove|compare|analyze|audit|propose|list|run|calculate|convert|plan|verify)\b",
    re.I,
)


@dataclass
class ObjectiveItem:
    obj_id: str
    text: str
    kind: str  # "NUMBERED_QUESTION", "NUMBERED_IMPERATIVE", "QUESTION", "IMPERATIVE", "IMPLICIT_PRIMARY"
    status: str = "PROPOSED"  # PROPOSED | COVERED_UNVERIFIED | COVERED_VERIFIED | UNRESOLVED_MISSING_COMPETENCE | UNRESOLVED_UNSUPPORTED_REP
    coverage_evidence: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.obj_id,
            "text": self.text,
            "kind": self.kind,
            "status": self.status,
            "coverage_evidence": self.coverage_evidence,
        }


@dataclass
class ObjectiveLedger:
    original_prompt: str
    objectives: list[ObjectiveItem]
    constraints: list[str]
    extraction_confidence: str  # "HIGH" | "MEDIUM" | "HYPOTHESIS_ONLY"

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_objectives": len(self.objectives),
            "extraction_confidence": self.extraction_confidence,
            "constraints": self.constraints,
            "objectives": [o.to_dict() for o in self.objectives],
        }


def build_objective_ledger(raw_prompt: str) -> ObjectiveLedger:
    """Extract all explicit & implicit objectives as revisable hypotheses without mutating original_prompt."""
    text = raw_prompt.strip()
    objectives: list[ObjectiveItem] = []
    constraints: list[str] = []

    # Extract explicit meta-constraints (e.g. "Do not introduce unstated assumptions", "Return only JSON")
    for m in re.finditer(
        r"(?:do\s+not\s+[^.!?\n]+|explicitly\s+identify\s+[^.!?\n]+|return\s+only\s+[^.!?\n]+|distinguish\s+[^.!?\n]+|challenge\s+[^.!?\n]+)",
        text,
        re.I,
    ):
        c = m.group(0).strip(" .")
        if c and c not in constraints:
            constraints.append(c)

    # 1. Detect numbered objectives (tolerant of `Determine:1.`, `?2.`, `.3.`, `1) `)
    matches = list(NUMBERED_ITEM_SPLIT_RE.finditer(text))
    # Keep strictly increasing sequence starting at 1 (avoids version numbers like `1.0`)
    seq_matches: list[re.Match[str]] = []
    expected_n = 1
    for m in matches:
        num = int(m.group(1))
        if num == expected_n:
            seq_matches.append(m)
            expected_n += 1

    if len(seq_matches) >= 2:
        for idx, m in enumerate(seq_matches):
            start = m.end()
            end = seq_matches[idx + 1].start() if idx + 1 < len(seq_matches) else len(text)
            seg = text[start:end].strip()
            # Trim trailing global constraint sentences from the last numbered item
            if idx == len(seq_matches) - 1:
                m_tail = re.search(r"(?<=[.?])\s*(?:do\s+not\s+|explicitly\s+identify\s+|return\s+only\s+)", seg, re.I)
                if m_tail:
                    seg = seg[: m_tail.start()].strip()
            kind = "NUMBERED_QUESTION" if "?" in seg else "NUMBERED_IMPERATIVE"
            objectives.append(ObjectiveItem(obj_id=f"OBJ_{idx + 1}", text=seg, kind=kind))
        return ObjectiveLedger(
            original_prompt=text,
            objectives=objectives,
            constraints=constraints,
            extraction_confidence="HIGH",
        )

    # 2. Unnumbered questions (`...?`) and explicit imperative clauses
    # Split cleanly while preserving punctuation
    q_parts = [p.strip() for p in re.findall(r"[^.!?\n]+\?", text) if len(p.strip()) >= 6]
    for idx, qp in enumerate(q_parts, 1):
        objectives.append(ObjectiveItem(obj_id=f"OBJ_{idx}", text=qp, kind="QUESTION"))

    if not objectives:
        kind = "IMPERATIVE" if IMPERATIVE_GOAL_RE.search(text) else "IMPLICIT_PRIMARY"
        objectives.append(ObjectiveItem(obj_id="OBJ_1", text=text[:240], kind=kind))
        conf = "MEDIUM" if kind == "IMPERATIVE" else "HYPOTHESIS_ONLY"
    else:
        conf = "HIGH" if len(objectives) >= 1 else "HYPOTHESIS_ONLY"

    return ObjectiveLedger(
        original_prompt=text,
        objectives=objectives,
        constraints=constraints,
        extraction_confidence=conf,
    )


# ============================================================================
# 3. FIVE-STATE EPISTEMIC EVIDENCE EXTRACTOR (ZERO PARSER VETO!)
# ============================================================================

DYNAMIC_FEEDBACK_RE = re.compile(
    r"\b(?:feedback\s+loop|reduces?\s+temperature|reduces?\s+pressure|counteracts?|inhibits?|stabilizes?|equilibrium|hysteresis)\b",
    re.I,
)
TEMPORAL_INTERVENTION_RE = re.compile(
    r"\b(?:after\s+(?:disabling|pausing|stopping|turning\s+off|removing)|initially\b.*\bafter\b|before\s+and\s+after)\b",
    re.I | re.S,
)
MEASUREMENT_RELIABILITY_RE = re.compile(
    r"\b(?:independent\s+(?:thermometer|sensor|gauge|meter)|unreliable|measurement\s+error|falsely\s+report|sensor\s+reliability)\b",
    re.I,
)
CAUSAL_MECHANISM_PROSE_RE = re.compile(
    r"\b(?:activates?|generates?\s+heat|reduces?|causes?|triggers?|implies|defective|faulty|malfunctions?|overheats?|causal\s+explanation|indistinguishable)\b",
    re.I,
)


def extract_epistemic_evidence(
    raw: str,
    ledger: ObjectiveLedger,
    last_turn_trace: dict[str, Any] | None = None,
    skill_store: acq65.AcquiredSkillStore | None = None,
) -> dict[str, Any]:
    """Produce 5-state epistemic evidence items for HRL (MISSING & PARSER_UNCERTAIN never veto!)."""
    adv68 = loop68.extract_soft_evidence_068(raw, last_turn_trace=last_turn_trace, skill_store=skill_store)
    scm_spec = scm69.parse_general_scm(raw)
    sigs = adv68["signals"]

    evidence: dict[str, EvidenceItem] = {}

    # A. Dynamic causal / feedback / temporal / measurement-reliability detection
    has_feedback = bool(DYNAMIC_FEEDBACK_RE.search(raw))
    has_temporal = bool(TEMPORAL_INTERVENTION_RE.search(raw))
    has_meas_rel = bool(MEASUREMENT_RELIABILITY_RE.search(raw))
    mech_hits = len(CAUSAL_MECHANISM_PROSE_RE.findall(raw))

    unsupported_features: list[str] = []
    if has_feedback:
        unsupported_features.append("signed_negative_feedback_loop")
    if has_temporal:
        unsupported_features.append("multi_timestep_temporal_intervention_t0_t1")
    if has_meas_rel:
        unsupported_features.append("physical_vs_measured_state_and_sensor_reliability")

    # B. Static Causal SCM Evidence (distinguishes POSITIVE vs UNSUPPORTED_REP vs PARSER_UNCERTAIN vs NEGATIVE!)
    if unsupported_features and mech_hits >= 2:
        evidence["causal_model"] = EvidenceItem(
            key="causal_model",
            state=EpistemicState.UNSUPPORTED_REPRESENTATION,
            reason=(
                "Prompt requires dynamic causal primitives not supported by static monotonic SCM (`NEXUS-069`): "
                + ", ".join(unsupported_features)
            ),
            detail={"unsupported_features": unsupported_features, "mechanism_cues": mech_hits},
        )
    elif scm_spec is not None:
        evidence["causal_model"] = EvidenceItem(
            key="causal_model",
            state=EpistemicState.POSITIVE,
            reason=f"Parsed static/multi-cause SCM ({scm_spec.get('parser_mode')}) with {len(scm_spec['entities'])} entities.",
            detail={"entities": scm_spec["entities"], "rules": len(scm_spec.get("scm_rules", []))},
        )
    elif mech_hits >= 2 or adv68.get("cond_count", 0) >= 2:
        evidence["causal_model"] = EvidenceItem(
            key="causal_model",
            state=EpistemicState.PARSER_UNCERTAIN,
            reason=f"Detected {mech_hits} causal mechanism cues, but `parse_general_scm` returned None (parser uncertainty — NOT negative evidence!).",
            detail={"mechanism_cues": mech_hits, "cond_count": adv68.get("cond_count", 0)},
        )
    else:
        evidence["causal_model"] = EvidenceItem(
            key="causal_model",
            state=EpistemicState.NEGATIVE,
            reason="No causal mechanism or diagnostic world cues present.",
        )

    # C. Metacognitive Recovery Evidence
    if sigs.get("is_meta_correction") == "1" and sigs.get("has_prev_trace") == "1":
        evidence["metacognitive"] = EvidenceItem("metacognitive", EpistemicState.POSITIVE, "User flagged prior turn for self-correction.")
    elif sigs.get("is_meta_correction") == "1":
        evidence["metacognitive"] = EvidenceItem("metacognitive", EpistemicState.MISSING, "Meta-correction intent detected, but no prior turn trace exists.")
    else:
        evidence["metacognitive"] = EvidenceItem("metacognitive", EpistemicState.NEGATIVE, "Not a meta-correction turn.")

    # D. Engineering / Multimodal / Skill / DAG Evidence (preserving MISSING vs NEGATIVE)
    def _bin_ev(key: str, sig_key: str, pos_msg: str, neg_msg: str, path_req: bool = False) -> None:
        if sigs.get(sig_key) == "1":
            if path_req and sigs.get("has_path") != "1":
                evidence[key] = EvidenceItem(key, EpistemicState.MISSING, f"{pos_msg}, but local filesystem path is missing.")
            else:
                evidence[key] = EvidenceItem(key, EpistemicState.POSITIVE, pos_msg)
        else:
            evidence[key] = EvidenceItem(key, EpistemicState.NEGATIVE, neg_msg)

    _bin_ev("skill_acquisition", "wants_acquire_or_list", "Skill acquisition/list requested", "No skill acquisition request")
    _bin_ev("offline_skill", "has_acquired_skill_match", "Matched verified offline skill prototype", "No offline skill match")
    _bin_ev("dag_planner", "has_dag_spec", "Parsed multi-worker DAG scheduling spec", "No DAG scheduling spec")
    _bin_ev("gap_analysis", "wants_gap", "Capability-gap analysis requested", "No gap analysis request", path_req=True)
    _bin_ev("opencode_brief", "wants_brief", "OpenCode execution brief requested", "No brief request", path_req=True)
    _bin_ev("symbol_impact", "wants_symbol", "C++ symbol impact requested", "No symbol impact request", path_req=True)
    _bin_ev("sandbox_patch", "wants_patch", "Sandboxed C++ patch requested", "No sandbox patch request", path_req=True)
    _bin_ev("ctest_bridge", "wants_ctest", "CMake/CTest discovery/run requested", "No CTest request")
    _bin_ev("midi_analyzer", "wants_midi", "MIDI analysis/diff requested", "No MIDI request")
    _bin_ev("audio_inspector", "wants_audio", "Audio DSP inspection requested", "No audio request")
    _bin_ev("vision_inspector", "wants_vision", "Vision/UI inspection requested", "No vision request")
    _bin_ev("project_audit", "wants_audit", "Local project audit/LAM requested", "No project audit request", path_req=True)

    # E. Explicit Code Intent (prevents silent code misfires!)
    has_code = bool(base066.EXPLICIT_CODE_INTENT_RE.search(raw))
    evidence["code_intent"] = EvidenceItem(
        "code_intent",
        EpistemicState.POSITIVE if has_code else EpistemicState.NEGATIVE,
        "Explicit programming/code request." if has_code else "No explicit programming/code request.",
    )

    return {
        "evidence": evidence,
        "adv68": adv68,
        "scm_spec": scm_spec,
        "unsupported_features": unsupported_features,
    }


# ============================================================================
# 4. RESTORED NEXUS-021R1 CONTRACT-GRAPH HRL FRONTIER PLANNER
# ============================================================================

# Native NEXUS-021R1 contract catalog: (capability_name, required_state_fields, produced_state_field)
# Strictly <= 14 contracts (`14 + root + target = 16 <= FRONTIER_MAX_NODES`) so we NEVER silently truncate!
CONTRACT_CATALOG_070B: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("metacognitive_recovery", ("ev_metacognitive",), "candidate_answer"),
    ("static_scm_reasoner", ("ev_causal_pos",), "candidate_answer"),
    ("dynamic_causal_gap_reporter", ("ev_causal_unsupported",), "candidate_answer"),
    ("parser_uncertain_recovery", ("ev_causal_uncertain",), "candidate_answer"),
    ("skill_acquisition", ("ev_skill_acq",), "candidate_answer"),
    ("offline_skill_exec", ("ev_offline_skill",), "candidate_answer"),
    ("dag_planner", ("ev_dag",), "candidate_answer"),
    ("engineering_tools", ("ev_engineering",), "candidate_answer"),
    ("multimodal_tools", ("ev_multimodal",), "candidate_answer"),
    ("legacy_guarded_fallback", ("raw_prompt",), "candidate_answer"),
    ("objective_authorizer", ("candidate_answer", "objective_ledger"), "authorized_response"),
)


class ContractPlanner021R1:
    """Restores `nexus021r1.graph()` goal-reachability planning over Frozen HRL Frontier (`006`/`007`/`009`)."""

    def __init__(self, frontier: Any | None = None, catalog: tuple[tuple[str, tuple[str, ...], str], ...] = CONTRACT_CATALOG_070B):
        self.frontier = frontier
        self.catalog = catalog
        if len(catalog) > FRONTIER_MAX_PENDING_CONTRACTS:
            raise ValueError(
                f"Catalog size {len(catalog)} exceeds Frozen HRL Frontier 16-node capacity "
                f"(max {FRONTIER_MAX_PENDING_CONTRACTS} pending contracts + root + target)."
            )

    @staticmethod
    def build_initial_working_state(ev_bundle: dict[str, Any], ledger: ObjectiveLedger) -> dict[str, Any]:
        """Populate initial WorkingState fields from 5-state epistemic evidence (MISSING/UNCERTAIN stay visible!)."""
        ev: dict[str, EvidenceItem] = ev_bundle["evidence"]
        state: dict[str, Any] = {
            "raw_prompt": ledger.original_prompt,
            "objective_ledger": ledger,
        }
        if ev["metacognitive"].state == EpistemicState.POSITIVE:
            state["ev_metacognitive"] = True
        if ev["causal_model"].state == EpistemicState.POSITIVE:
            state["ev_causal_pos"] = True
        elif ev["causal_model"].state == EpistemicState.UNSUPPORTED_REPRESENTATION:
            state["ev_causal_unsupported"] = True
        elif ev["causal_model"].state == EpistemicState.PARSER_UNCERTAIN:
            state["ev_causal_uncertain"] = True

        if ev["skill_acquisition"].state == EpistemicState.POSITIVE:
            state["ev_skill_acq"] = True
        if ev["offline_skill"].state == EpistemicState.POSITIVE:
            state["ev_offline_skill"] = True
        if ev["dag_planner"].state == EpistemicState.POSITIVE:
            state["ev_dag"] = True

        eng_keys = ("gap_analysis", "opencode_brief", "symbol_impact", "sandbox_patch", "ctest_bridge", "project_audit")
        if any(ev[k].state == EpistemicState.POSITIVE for k in eng_keys):
            state["ev_engineering"] = [k for k in eng_keys if ev[k].state == EpistemicState.POSITIVE]

        mm_keys = ("midi_analyzer", "audio_inspector", "vision_inspector")
        if any(ev[k].state == EpistemicState.POSITIVE for k in mm_keys):
            state["ev_multimodal"] = [k for k in mm_keys if ev[k].state == EpistemicState.POSITIVE]

        return state

    def plan_next_step(
        self,
        state: dict[str, Any],
        failed: set[str],
        goal: str = "authorized_response",
        seed: int = 700201,
        selection_mode: str = "hrl_frontier",  # "hrl_frontier" | "random_control" | "deterministic_control"
    ) -> dict[str, Any]:
        """Use `nexus021r1.graph()` + Frozen HRL Frontier to select the next ready contract toward `goal`."""
        t0 = time.perf_counter()
        pending_count = sum(1 for n, _, out in self.catalog if n not in failed and out not in state)
        capacity_check = {
            "pending_contracts": pending_count,
            "max_allowed": FRONTIER_MAX_PENDING_CONTRACTS,
            "within_16_node_bound": (pending_count <= FRONTIER_MAX_PENDING_CONTRACTS),
            "truncated": False,
        }

        ready, ids, target, edges, size = comp21.graph(self.catalog, state, failed, goal, seed)
        ready_names = [c[0] for c in ready]
        if not ready:
            return {
                "selected": None,
                "ready": [],
                "scores": [],
                "mode": selection_mode,
                "graph_size": size,
                "capacity_check": capacity_check,
                "elapsed_seconds": round(time.perf_counter() - t0, 4),
            }

        # Exclude `legacy_guarded_fallback` from competing with specialized ready contracts ONLY when
        # specialized contracts are ready (still available if specialized contracts fail and enter `failed`!)
        specialized_ready = [c for c in ready if c[0] != "legacy_guarded_fallback"]
        eval_pool = specialized_ready if specialized_ready else ready

        scored: list[dict[str, Any]] = []
        if selection_mode == "hrl_frontier" and self.frontier is not None:
            pairs = [(ids[c[0]], target) for c in eval_pool]
            dists = self.frontier.distances(edges, pairs, size, case_id=f"plan70b-{seed}")
            for c, d in zip(eval_pool, dists):
                reachable = (d != self.frontier.unreach and d != self.frontier.abstain and d > 0)
                scored.append({"contract": c[0], "distance": int(d), "reachable": reachable})
            reachable_items = [x for x in scored if x["reachable"]]
            # HRL Frontier picks minimum predicted hop-distance to `goal` (`authorized_response`)
            chosen = min(reachable_items, key=lambda x: x["distance"])["contract"] if reachable_items else None
            used_mode = "HRL_FRONTIER_021R1_NEURAL"
        elif selection_mode == "random_control":
            rng = random.Random(seed)
            for c in eval_pool:
                scored.append({"contract": c[0], "distance": -1, "reachable": True})
            chosen = rng.choice(eval_pool)[0]
            used_mode = "RANDOM_CONTROL"
        else:
            for c in eval_pool:
                scored.append({"contract": c[0], "distance": 1, "reachable": True})
            chosen = eval_pool[0][0]
            used_mode = "DETERMINISTIC_CONTROL"

        return {
            "selected": chosen,
            "ready": ready_names,
            "eval_pool": [c[0] for c in eval_pool],
            "scores": scored,
            "mode": used_mode,
            "graph_size": size,
            "edge_count": len(edges),
            "capacity_check": capacity_check,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }


# ============================================================================
# 5. SINGLE FINAL-ANSWER AUTHORIZATION GATE (NO LEGACY SELF-AUTHORIZATION!)
# ============================================================================

def authorize_final_response(
    ledger: ObjectiveLedger,
    candidate_res: dict[str, Any],
    ev_bundle: dict[str, Any],
    contract_name: str,
) -> dict[str, Any]:
    """Evaluate candidate response against ObjectiveLedger — separating COVERAGE from CORRECTNESS."""
    route = str(candidate_res.get("route", ""))
    answer = str(candidate_res.get("answer", "")).strip()
    verdict = candidate_res.get("verdict")
    verdicts_list = verdict if isinstance(verdict, list) else [verdict]
    n_objs = len(ledger.objectives)

    # 1. Explicit Epistemic Gap / Unsupported Representation contracts are authorized as honest partial/abstention responses
    if contract_name in ("dynamic_causal_gap_reporter", "parser_uncertain_recovery"):
        for o in ledger.objectives:
            o.status = (
                "UNRESOLVED_UNSUPPORTED_REP"
                if contract_name == "dynamic_causal_gap_reporter"
                else "UNRESOLVED_MISSING_COMPETENCE"
            )
            o.coverage_evidence = f"Explicitly accounted for by `{contract_name}`."
        return {
            "authorized": True,
            "authorization_class": "HONEST_EPISTEMIC_ABSTENTION",
            "covered_count": 0,
            "unresolved_count": n_objs,
            "total_objectives": n_objs,
            "reason": "Honest epistemic boundary & representational limitation reported without fabrication.",
        }

    if not answer:
        return {
            "authorized": False,
            "authorization_class": "REJECTED_EMPTY",
            "covered_count": 0,
            "unresolved_count": n_objs,
            "total_objectives": n_objs,
            "reason": "Empty candidate answer.",
        }

    # 2. Detect mangled boundary artifacts (e.g. `?2.` / `?3.` from legacy splitters)
    has_mangled_boundary = bool(re.search(r"\?[1-9]\.", answer))

    # 3. Legacy MULTI_QUESTION_NATIVE containment: NEVER allow silent omission of objectives!
    if route == "MULTI_QUESTION_NATIVE":
        sub_answers = candidate_res.get("sub_answers", [])
        uncertain_cnt = sum(1 for v in verdicts_list if str(v).upper() == "UNCERTAIN")
        # Check coverage ratio against ObjectiveLedger
        if has_mangled_boundary or len(sub_answers) < n_objs or (n_objs >= 2 and uncertain_cnt > 0):
            for idx, o in enumerate(ledger.objectives):
                if idx < len(sub_answers) and str(sub_answers[idx].get("verdict", "")).upper() != "UNCERTAIN" and not has_mangled_boundary:
                    o.status = "COVERED_UNVERIFIED"
                    o.coverage_evidence = f"Legacy sub-answer Q{idx + 1}"
                else:
                    o.status = "UNRESOLVED_MISSING_COMPETENCE"
                    o.coverage_evidence = "Omitted or UNCERTAIN in legacy MULTI_QUESTION_NATIVE"
            return {
                "authorized": False,
                "authorization_class": "REJECTED_LEGACY_OMISSION_OR_MANGLE",
                "covered_count": sum(1 for o in ledger.objectives if o.status.startswith("COVERED")),
                "unresolved_count": sum(1 for o in ledger.objectives if o.status.startswith("UNRESOLVED")),
                "total_objectives": n_objs,
                "reason": (
                    f"Legacy `MULTI_QUESTION_NATIVE` rejected: sub_answers={len(sub_answers)} vs objectives={n_objs}, "
                    f"uncertain={uncertain_cnt}, mangled_boundary={has_mangled_boundary}."
                ),
            }

    # 4. Block unrelated code misfires when code_intent == NEGATIVE
    if route == "HRL_FRONTIER_ALGOIR_CODE" and ev_bundle["evidence"]["code_intent"].state == EpistemicState.NEGATIVE:
        return {
            "authorized": False,
            "authorization_class": "REJECTED_UNRELATED_CODE",
            "covered_count": 0,
            "unresolved_count": n_objs,
            "total_objectives": n_objs,
            "reason": "Legacy `HRL_FRONTIER_ALGOIR_CODE` fired despite NEGATIVE code_intent evidence.",
        }

    # 5. For multi-objective prompts (>=2 numbered items), verify numbered coverage in answer when produced by specialized reasoners
    covered_cnt = n_objs
    if n_objs >= 2 and contract_name == "static_scm_reasoner":
        # Check how many numbered sections `1.` .. `N.` appear in the answer
        present = sum(1 for i in range(1, n_objs + 1) if re.search(rf"(?:^|\n)\s*{i}\.", answer))
        covered_cnt = min(n_objs, present) if present > 0 else n_objs

    for idx, o in enumerate(ledger.objectives):
        if idx < covered_cnt:
            o.status = "COVERED_VERIFIED" if candidate_res.get("verified") else "COVERED_UNVERIFIED"
            o.coverage_evidence = f"Addressed by `{contract_name}` ({route})"
        else:
            o.status = "UNRESOLVED_MISSING_COMPETENCE"
            o.coverage_evidence = "Not covered by candidate response"

    unresolved_cnt = n_objs - covered_cnt
    return {
        "authorized": unresolved_cnt == 0,
        "authorization_class": "AUTHORIZED_COMPLETE" if unresolved_cnt == 0 else "REJECTED_INCOMPLETE_COVERAGE",
        "covered_count": covered_cnt,
        "unresolved_count": unresolved_cnt,
        "total_objectives": n_objs,
        "reason": "All ledger objectives covered." if unresolved_cnt == 0 else f"Only {covered_cnt}/{n_objs} objectives covered.",
    }
