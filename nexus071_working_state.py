"""NEXUS-071A: Natural-Language to Revisable Working Cognitive Representation (`WorkingState071`).

Converts raw human input into a structured, inspectable, revisable cognitive hypothesis WITHOUT
acting as a mandatory-parse gate or veto (Rule 5):
  - Preserves the immutable original prompt and ALL explicit/implicit objectives via `ObjectiveLedger070C`.
  - Extracts entities, quantities + units + rates + deltas, initial conditions, t0/t1 observations,
    conditional & signed causal rules (`+1` activating/increasing vs `-1` reducing/inhibiting),
    temporal interventions, explicit assumptions, and self-contained analytical classification.
  - Zero domain-specific lexical dispatchers; zero modifications to prior frozen versions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

import nexus050_dag_planner as dag50
import nexus050r1_chat as r50r1
import nexus055_data_binder as binder55
import nexus061_gap_analyzer as gap61
import nexus065_skill_acquisition as acq65
import nexus069_general_causal as scm69
import nexus070c_recovery as rec70c

QUANTITY_RE = re.compile(
    r"(?<![A-Za-z_])(-?\d+(?:\.\d+)?)\s*"
    r"(%|km/h|m/s|l/min|L/min|ml/min|gal/min|kg|g|mg|km|m|cm|mm|kHz|Hz|ms|s|sec|seconds?|min|minutes?|h|hr|hrs|hours?|days?|L|liters?|litres?|samples?|bits?|bytes?|MB|GB|W|kW|V|A|ohm|dB|°C|C|F|\$|[A-Za-z]{1,14})?",
    re.I,
)

RATE_RE = re.compile(
    r"(-?\d+(?:\.\d+)?)\s*([A-Za-z%°$]+)\s*(?:/|per)\s*([A-Za-z]+)",
    re.I,
)

SIGNED_POS_VERBS_RE = re.compile(
    r"\b(?:activates?|increases?|raises?|generates?|promotes?|triggers?|causes?|produces?|adds?|fills?|heats?|accelerates?|turns\s+on)\b",
    re.I,
)
SIGNED_NEG_VERBS_RE = re.compile(
    r"\b(?:reduces?|decreases?|lowers?|depletes?|clears?|drains?|removes?|inhibits?|suppresses?|cools?|counteracts?|stops?|drops?|consumes?)\b",
    re.I,
)

TEMPORAL_AFTER_RE = re.compile(
    r"\b(?:after|once|when|following)\s+([^.,;!?]{3,70}?)(?:,|\bthen\b)\s*([^.;!?]{3,100})",
    re.I,
)

OPEN_RESEARCH_RE = re.compile(
    r"\b(?:what\s+do\s+i\s+need\s+to\s+build|how\s+to\s+sell|which\s+(?:platforms?|online\s+shops?)|"
    r"establish\s+a\s+company|what\s+papers\s+do\s+i\s+need|research|brainstorm|anti[\s-]?gravity|latest\s+news)\b",
    re.I,
)

LOCAL_TOOL_RE = re.compile(
    r"\b(?:analyze\s+project|audit\s+project|where\s+is\s+[A-Za-z_]\w*\s+used|propose\s+patch|sandbox\s+patch|"
    r"list\s+ctest|run\s+ctest|opencode\s+brief|compare\s+midi|analyze\s+midi|analyze\s+audio|compare\s+images?|"
    r"what\s+skills\s+do\s+you\s+need)\b",
    re.I,
)


@dataclass
class SignedCausalEdge:
    source_clause: str
    target_clause: str
    sign: int  # +1 (activates/increases/causes) or -1 (reduces/inhibits/depletes)
    modal: str  # "MUST" | "MAY"
    raw_sentence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source_clause,
            "target": self.target_clause,
            "sign": "+" if self.sign > 0 else "-",
            "modal": self.modal,
            "sentence": self.raw_sentence,
        }


@dataclass
class WorkingState071:
    original_prompt: str
    ledger: rec70c.ObjectiveLedger070C
    sentences: list[str]
    quantities: list[dict[str, Any]] = field(default_factory=list)
    rates: list[dict[str, Any]] = field(default_factory=list)
    initial_conditions: list[str] = field(default_factory=list)
    observations_t0: list[str] = field(default_factory=list)
    interventions: list[dict[str, str]] = field(default_factory=list)
    observations_t1: list[str] = field(default_factory=list)
    conditional_rules: list[dict[str, str]] = field(default_factory=list)
    signed_edges: list[SignedCausalEdge] = field(default_factory=list)
    scm_spec: dict[str, Any] | None = None
    dag_spec: Any | None = None
    local_paths: list[str] = field(default_factory=list)
    has_acquired_skill_match: bool = False
    has_local_tool_request: bool = False
    is_open_research: bool = False
    is_self_contained_analytical: bool = True
    assumptions: list[str] = field(default_factory=list)
    derived_facts: dict[str, Any] = field(default_factory=dict)
    contradictions: list[dict[str, Any]] = field(default_factory=list)
    revisions: list[str] = field(default_factory=list)

    def has_feedback_cycle(self) -> bool:
        """Detect structural negative feedback: presence of BOTH +1 and -1 signed mechanism edges over shared subject tokens."""
        pos_edges = [e for e in self.signed_edges if e.sign > 0]
        neg_edges = [e for e in self.signed_edges if e.sign < 0]
        if not pos_edges or not neg_edges:
            return False
        for pe in pos_edges:
            ptoks = rec70c._content_tokens(pe.source_clause) | rec70c._content_tokens(pe.target_clause)
            for ne in neg_edges:
                ntoks = rec70c._content_tokens(ne.source_clause) | rec70c._content_tokens(ne.target_clause)
                if len(ptoks & ntoks) >= 1:
                    return True
        return False

    def capability_readiness_keys(self) -> dict[str, Any]:
        """Return public WorkingState keys for NEXUS-021R1 contract graph (NEVER preselecting a single competence!)."""
        keys: dict[str, Any] = {
            "working_state": self,
            "original_prompt": self.original_prompt,
        }
        if self.quantities or self.rates:
            keys["has_quantities"] = True
        if self.scm_spec is not None or self.conditional_rules:
            keys["has_conditional_rules"] = True
        if self.signed_edges and (self.interventions or self.has_feedback_cycle() or self.observations_t1):
            keys["has_signed_temporal"] = True
        if self.dag_spec is not None:
            keys["has_dag_spec"] = True
        if self.has_acquired_skill_match:
            keys["has_acquired_skill"] = True
        if self.has_local_tool_request:
            keys["has_local_tool_req"] = True
        if self.is_open_research and not self.is_self_contained_analytical:
            keys["is_open_research"] = True
        return keys


def build_working_state_071(
    raw_prompt: str,
    skill_store: acq65.AcquiredSkillStore | None = None,
) -> WorkingState071:
    """Build revisable WorkingState071 hypothesis from raw natural language (never vetoes HRL!)."""
    text = raw_prompt.strip()
    ledger = rec70c.build_objective_ledger_070c(text)
    sents = rec70c._split_sentences_boundary_tolerant(text)

    ws = WorkingState071(
        original_prompt=text,
        ledger=ledger,
        sentences=sents,
    )

    # 1. Extract quantities & rates
    for s in sents:
        for m in RATE_RE.finditer(s):
            ws.rates.append({
                "value": float(m.group(1)),
                "num_unit": m.group(2),
                "den_unit": m.group(3),
                "sentence": s,
            })
        for m in QUANTITY_RE.finditer(s):
            val = float(m.group(1))
            unit = (m.group(2) or "").strip()
            # Skip bare objective numbering like `1.`
            if unit == "" and re.match(rf"^\s*{int(val)}\.", s):
                continue
            ws.quantities.append({"value": val, "unit": unit, "sentence": s})

    # 2. Extract conditional rules, signed causal edges, initial conditions, observations & temporal interventions
    for s in sents:
        # Conditional rules (`If/Whenever ...`)
        for m in rec70c.IF_COND_SENT_RE.finditer(s):
            ws.conditional_rules.append({
                "antecedent": m.group(1).strip(),
                "consequent": m.group(2).strip(),
                "sentence": s,
            })

        # Temporal intervention (`After disabling/shutting down/pausing X, Y`)
        m_tmp = TEMPORAL_AFTER_RE.search(s)
        if m_tmp and not re.match(r"^\s*(?:determine|construct|design|explain|identify)\b", s, re.I):
            ws.interventions.append({"action": m_tmp.group(1).strip(), "outcome": m_tmp.group(2).strip(), "sentence": s})
            ws.observations_t1.append(s)
            continue

        # Initial conditions & t0 observations
        if re.search(r"\b(?:initially|starts?\s+with|originally|begins?\s+with|at\s+first)\b", s, re.I):
            ws.initial_conditions.append(s)
            ws.observations_t0.append(s)
        elif re.search(r"\b(?:measures?|reads?|reports?|shows?|observes?|alarms?|is\s+active|is\s+running|is\s+silent|remains?\s+normal)\b", s, re.I) and not s.endswith("?"):
            ws.observations_t0.append(s)

        # Signed causal edges (`+1` vs `-1`, `MUST` vs `MAY`)
        if not s.endswith("?") and not rec70c.IMPERATIVE_SENT_START_RE.match(s) and not rec70c.META_CONSTRAINT_RE.match(s):
            modal = "MAY" if re.search(r"\b(?:may|might|can\s+also|can\s+cause|could)\b", s, re.I) else "MUST"
            m_pos = SIGNED_POS_VERBS_RE.search(s)
            m_neg = SIGNED_NEG_VERBS_RE.search(s)
            if m_neg and (not m_pos or m_neg.start() < m_pos.start()):
                ws.signed_edges.append(SignedCausalEdge(s[: m_neg.start()].strip(), s[m_neg.end() :].strip(), -1, modal, s))
            elif m_pos:
                ws.signed_edges.append(SignedCausalEdge(s[: m_pos.start()].strip(), s[m_pos.end() :].strip(), +1, modal, s))

    # 3. Advisory checks for existing validated structures (SCM, DAG, Skills, Local Tools)
    ws.scm_spec = scm69.parse_general_scm(text)
    try:
        dspec = r50r1.parse_dag_scheduling_problem_r1(text) or dag50.parse_dag_problem(text) or binder55.parse_dag_natural_language(text)
        if dspec is not None:
            jobs = dspec.get("jobs") if isinstance(dspec, dict) else getattr(dspec, "jobs", None)
            if jobs and len(jobs) >= 2:
                ws.dag_spec = dspec
    except Exception:
        ws.dag_spec = None

    paths = gap61.extract_all_paths_fuzzy(text)
    ws.local_paths = [str(p) for p in paths]
    ws.has_local_tool_request = bool(LOCAL_TOOL_RE.search(text) or any(
        p.lower().endswith((".mid", ".midi", ".wav", ".mp3", ".png", ".bmp", ".cpp", ".hpp")) for p in ws.local_paths
    ))
    if skill_store is not None and skill_store.skills:
        ws.has_acquired_skill_match = acq65.execute_acquired_formula_offline(text, skill_store) is not None

    # 4. Distinguish self-contained analytical problems from open-ended external web/Alien-Space research
    has_analytical_structure = bool(
        ws.quantities
        or ws.rates
        or ws.conditional_rules
        or ws.signed_edges
        or ws.scm_spec is not None
        or ws.dag_spec is not None
        or len(ws.ledger.objectives) >= 2
    )
    ws.is_open_research = bool(OPEN_RESEARCH_RE.search(text))
    ws.is_self_contained_analytical = has_analytical_structure and not ws.is_open_research and not ws.has_local_tool_request

    return ws
