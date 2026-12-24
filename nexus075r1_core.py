"""NEXUS-075R1: Native Cognitive Authority Over 015IR3 + 021R1 + 019R1.

Restores genuine cognitive authority without new neural parameters or training:
  - A. Removes exclusive `_select_goal_for_prompt()` dispatch; decomposes prompts into
       an independent Objective Ledger (`OBJ_1..OBJ_M`) with non-exclusive candidate
       capabilities planned by Frozen HRL Frontier (`021R1` `Composer`).
  - B. Restores full `015IR3` / `015G` Formal VM mathematical competence (composed ASTs
       like `(7 + 5) * 3` + intermediate result reuse) and distinguishes unsupported
       expressions from linguistic grounding failure.
  - C. Separates execution success from cognitive verification (`VERIFIED_RESOLVED`,
       `VERIFICATION_FAILED`, `UNSUPPORTED_OPERATION`, `MISSING_EVIDENCE`, `UNRESOLVED`);
       failed verification triggers `021R1` `failed`-set exclusion and HRL replanning.
  - D. Preserves multiple objectives independently with explicit partial resolution.
  - E. Integrates scope-separated conversational memory backed by `015IR3` `EvidenceMemory`
       (`010` revisioned Journal) so follow-up turns resume prior work without cross-scope
       contamination.
  - F. Uses exact historical `021R1` Composer + Frozen HRL Frontier (`006/007/008/009`,
       `size <= 16`) and `019R1` Cartography (`005R6`), with ZERO `074` mandatory imports.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import random
import re
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus010 as mem010
import nexus015ir3 as ir3
import nexus019r1 as c19
import nexus021 as base021
import nexus021r1 as c21
import nexus050_dag_planner as dag050
import nexus055_data_binder as binder55
import nexus069_general_causal as scm069
import nexus070c_recovery as rec70c
import nexus071_working_state as ws71
import nexus073a_world as world73a

ROOT = Path(__file__).resolve().parent

# Bounded 12-contract catalog (12 + 2 = 14 <= 16 -> fits natively in 021R1 HRL Frontier size=16!)
TRUNK_CATALOG_075R1: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("evidence_lookup_015ir3", ("scope", "sources"), "certified_evidence"),
    ("epistemic_aggregate_015ir3", ("certified_evidence",), "epistemic_verdict"),
    ("formal_vm_015ir3", ("math_expression",), "formal_answer"),
    ("cartography_probe_019r1", ("cartography_request",), "cartography_report"),
    ("advisory_grounder", ("raw_text",), "semantic_hypothesis"),
    ("typed_world_073a", ("raw_text", "semantic_hypothesis"), "world_state_answer"),
    ("modus_tollens_deduce", ("raw_text",), "logical_verdict"),
    ("dag_planner_050", ("raw_text",), "dag_schedule"),
    ("causal_scm_069", ("raw_text",), "causal_verdict"),
    ("domain_midi_audio_060r2", ("media_path",), "media_audit"),
    ("domain_cpp_064", ("cpp_query",), "cpp_audit"),
    ("skill_store_065", ("skill_query",), "skill_answer"),
)


@dataclass
class ConversationalScopeState:
    scope: str
    turns: list[dict[str, Any]] = field(default_factory=list)
    last_math_answer: int | None = None
    named_values: dict[str, int] = field(default_factory=dict)
    unresolved_objectives: list[str] = field(default_factory=list)
    wm_store: Any = field(default_factory=binder55.WorkingMemoryStore)


def _extract_math_expression(text: str, scope_state: ConversationalScopeState) -> tuple[str | None, str | None]:
    """Extract a native mathematical expression for 015IR3/015G Formal VM (with conversational reuse).

    Returns `(expr, unsupported_reason)`. Never evaluates arithmetic itself — only prepares
    syntax for the real `015G` `Parser` + `VM` driven by Frozen HRL Frontier!
    """
    t = text.strip()
    lo = t.lower()

    # Follow-up conversational continuation referencing previous numeric result
    if scope_state.last_math_answer is not None:
        prev = str(scope_state.last_math_answer)
        m_mul = re.search(r"\b(?:multiply|times)\s+(?:that|it|the\s+result|previous|ans)\s+by\s+(\d+)\b", lo)
        if m_mul:
            return f"{prev}*{m_mul.group(1)}", None
        m_add = re.search(r"\b(?:add|plus)\s+(\d+)\s+(?:to\s+)?(?:that|it|the\s+result|previous|ans)\b", lo)
        if m_add:
            return f"{prev}+{m_add.group(1)}", None
        m_add2 = re.search(r"\b(?:that|it|the\s+result|previous|ans)\s+(?:plus|\+)\s*(\d+)\b", lo)
        if m_add2:
            return f"{prev}+{m_add2.group(1)}", None
        m_div0 = re.search(r"\bdivide\s+(?:that|it|the\s+result|previous|ans)\s+by\s+0\b", lo)
        if m_div0:
            return None, "Division by zero is outside the supported mathematical domain."

    # Explicit division by zero check -> UNSUPPORTED_EXPRESSION (distinct from grounding failure!)
    if re.search(r"(?:/|divided\s+by|\bmod\b)\s*0\b", lo):
        return None, "Division by zero is outside the supported mathematical domain."

    # Check for explicit arithmetic expression (composed or binary, e.g. "(7 + 5) * 3", "8 + 4", "2+3*4")
    # Avoid matching dates, numbered lists, or multi-sentence word problems unless clearly arithmetic
    clean = re.sub(r"^(?:what\s+is|compute|calculate|evaluate)\s+", "", t, flags=re.I).rstrip("?.! ").strip()
    if clean.lower() == "skills":
        return "skills", None

    # Substitute `$prev` / `ans` if present in current scope
    if scope_state.last_math_answer is not None:
        clean_sub = re.sub(r"\b(?:ans|\$prev)\b", str(scope_state.last_math_answer), clean, flags=re.I)
    else:
        clean_sub = clean

    # Pure composed expression or function call supported by 015G/015IR3
    if re.fullmatch(r"[\d\s\+\-\*/\(\)]+", clean_sub) and re.search(r"[\+\-\*/]", clean_sub):
        if "-" in clean_sub:
            # Check if subtraction is in 015G notation map later; pass through so VM reports unsupported honestly
            pass
        return re.sub(r"\s+", "", clean_sub), None
    if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*\s*\(\s*\d+(?:\s*,\s*\d+)?\s*\)", clean_sub):
        return clean_sub, None

    # Inline arithmetic sub-expression inside a natural-language objective (e.g. "Compute (7 + 5) * 3.")
    m_inline = re.search(r"(\(?\s*\d+\s*[\+\*]\s*\d+(?:\s*[\+\*\(\)]\s*\d+\s*)*\)?)", clean_sub)
    if m_inline and any(w in lo for w in ("what is", "compute", "calculate", "evaluate", "equals", "=")):
        expr = re.sub(r"\s+", "", m_inline.group(1))
        if re.search(r"[\+\*]", expr):
            return expr, None

    # Explicit unsupported operator (e.g., division/subtraction/negative when asking to compute)
    m_unsup = re.search(r"\b\d+\s*(?:/|-|\^)\s*\d+\b", clean_sub)
    if m_unsup and any(w in lo for w in ("what is", "compute", "calculate", "evaluate")):
        return m_unsup.group(0).replace(" ", ""), None

    return None, None


def _extract_objectives_075r1(prompt: str, scope_state: ConversationalScopeState) -> list[dict[str, str]]:
    """Build an independent Objective Ledger preserving all explicit, numbered, and follow-up objectives."""
    raw = prompt.strip()
    # Check if user is explicitly asking to resume unresolved objectives from prior turn
    if re.search(r"\b(?:unresolved|remaining|previous\s+objective|retry|resume)\b", raw.lower()) and scope_state.unresolved_objectives:
        return [{"id": f"OBJ_{i+1}", "text": obj, "origin": "resumed_from_memory"} for i, obj in enumerate(scope_state.unresolved_objectives)]

    # Split multi-objective prompts cleanly (numbered 1./2., or semicolon/newline imperative objectives)
    ledger = rec70c.build_objective_ledger_070c(raw)
    objs = [{"id": f"OBJ_{i+1}", "text": o.text.strip(), "origin": o.kind} for i, o in enumerate(ledger.objectives) if o.text.strip()]

    # Also detect two-part natural prompts joined by "Also," / "Second," / "And " with distinct question verbs
    if len(objs) <= 1:
        parts = re.split(r"(?:\n+|(?<=[\.\?\!])\s+(?=(?:Also|Second|Finally|Next|Then|Now|What\s+is|Calculate|Compute|Determine|Explain|Can\s+[A-Z])))", raw)
        q_parts = [p.strip() for p in parts if p.strip() and (
            p.strip().endswith("?")
            or re.match(r"^(?:Also|Second|Finally|Next|What\s+is|Calculate|Compute|Determine|Explain|Can\s+|Multiply|Add|Divide|Plan\s+|Prove)", p.strip(), flags=re.I)
        )]
        if len(q_parts) >= 2:
            objs = [{"id": f"OBJ_{i+1}", "text": qp, "origin": "multi_sentence_objective"} for i, qp in enumerate(q_parts)]

    if not objs:
        objs = [{"id": "OBJ_1", "text": raw, "origin": "full_prompt"}]
    return objs


def _candidate_goals_for_objective(
    obj_text: str,
    full_prompt: str,
    state: dict[str, Any],
) -> list[str]:
    """Propose NON-EXCLUSIVE candidate target fields (advisory ordering, ZERO veto!).

    Unlike `_select_goal_for_prompt()`, multiple candidate goals remain reachable so if
    verification rejects the first candidate, Frozen HRL Frontier (`021R1`) can replan!
    """
    lo_obj = obj_text.lower()
    lo_all = full_prompt.lower()
    cands: list[str] = []

    if "cartography_request" in state:
        cands.append("cartography_report")
    if "scope" in state and "sources" in state:
        cands.append("epistemic_verdict")
    if "math_expression" in state:
        cands.append("formal_answer")
    if ws71.build_working_state_071(full_prompt).dag_spec is not None and any(w in lo_obj for w in ("plan", "pipeline", "worker", "schedule", "json", "finish")):
        cands.append("dag_schedule")
    if scm069.parse_general_scm(full_prompt) is not None:
        cands.append("causal_verdict")
    if any(w in lo_obj for w in ("every", "all", "seal", "authorized", "can ", "determine whether")) and ("does not" in lo_all or "doesn't" in lo_all or "without" in lo_all):
        cands.append("logical_verdict")
    if any(w in lo_obj for w in ("how many", "inventory", "remain", "left", "after", "total", "week", "hour", "cycle", "value", "calculate", "compute")):
        cands.append("world_state_answer")

    # Always keep logical_verdict and world_state_answer as non-vetoed fallback candidates if relevant
    for extra in ("world_state_answer", "logical_verdict"):
        if extra not in cands:
            cands.append(extra)
    return cands


class Nexus075R1Core:
    """TRIL-Nexus Main Trunk (NEXUS-075R1): 015IR3 + 021R1 + 019R1 with Native Cognitive Authority."""

    def __init__(
        self,
        device: str = "cuda",
        checkpoints_dir: Path | None = None,
        seed: int = 75101,
    ):
        self.device_str = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        self.checkpoints_dir = (checkpoints_dir or (ROOT / "runs")).resolve()
        self.seed = seed

        # 1. Actual frozen 021R1 Runtime (005R6, 006, 007, 008, 009, 010, 015G formal_memory)
        self.rt_report: dict[str, Any] = {}
        args_ns = SimpleNamespace(
            device=self.device_str,
            checkpoints=self.checkpoints_dir,
            formal_memory=None,
            batch=8,
            seed=seed,
            smoke=False,
        )
        self.rt = base021.Runtime(args_ns, self.rt_report)
        self.composer = c21.Composer(self.rt)

        # 2. Actual 015IR3 Persistent EvidenceMemory (010 revisioned journal + exact index)
        self.evidence_memory = ir3.EvidenceMemory(mem010)
        self.scopes: dict[str, ConversationalScopeState] = {}
        self.active_scope: str = "default"
        self._advisory_grounder: Any = None
        self.last_turn_report: dict[str, Any] = {}

    def get_scope_state(self, scope: str | None = None) -> ConversationalScopeState:
        sc = scope or self.active_scope
        if sc not in self.scopes:
            self.scopes[sc] = ConversationalScopeState(scope=sc)
        return self.scopes[sc]

    def set_scope(self, scope: str) -> None:
        self.active_scope = scope.strip() or "default"
        self.get_scope_state(self.active_scope)

    def _get_advisory_grounder(self) -> Any:
        """Lazily load validated 073A baseline grounder (R4R13 1-bit) — ZERO 074 dependency!"""
        if self._advisory_grounder is not None:
            return self._advisory_grounder
        for rel_p in (
            Path("NEXUS-071R4R13-ACADEMY") / "selected.pt",
            Path("NEXUS-073B-IDENTITY") / "selected_073b.pt",
        ):
            cand = self.checkpoints_dir / rel_p
            if cand.exists():
                import nexus071r4r3_growth_grounder as g3
                self._advisory_grounder = g3.NeuralGrowthRelationalInterfaceR3(ckpt_path=cand, device=self.device_str)
                break
        return self._advisory_grounder

    def record_evidence(self, scope: str, source: str, value: int | None, status: str) -> None:
        self.evidence_memory.record(scope, source, value, status)

    def lookup_evidence(self, scope: str, source: str) -> tuple[list[tuple[int | None, str]], int | None, bool]:
        return self.evidence_memory.lookup(scope, source)

    def run_019r1_cartography_probe(self, seed: int = 190191, max_pairs: int = 12) -> dict[str, Any]:
        """Extension 2 (`NEXUS-019R1`): Live compositional geometry probe over frozen `005R6`."""
        study, hold, donors, _ = c19.manifest(seed)
        sub_hold = hold[:max_pairs]
        needed_pairs = set(sub_hold)
        for a, b in sub_hold:
            u, v = donors[(a, b)]
            needed_pairs.update([(a, v), (u, b), (u, v)])
        bank = c19.encode(self.rt.r6, sorted(needed_pairs), self.rt.d, bs=8)
        rect_last = c19.rectangles(bank["last"], sub_hold, donors)
        cosines, rel_errs = [], []
        for a, b in sub_hold:
            u, v = donors[(a, b)]
            g = c19.geom(rect_last[(a, b)], bank["last"][(a, b)], bank["last"][(u, v)])
            cosines.append(g["cosine"])
            rel_errs.append(g["relative_to_base"])
        return {
            "extension": "NEXUS-019R1",
            "backbone": "frozen_005R6_soft_corrupt",
            "held_out_pairs_tested": len(sub_hold),
            "mean_rectangle_cosine": round(sum(cosines) / max(1, len(cosines)), 4),
            "mean_relative_to_base": round(sum(rel_errs) / max(1, len(rel_errs)), 4),
            "compositional_geometry_verified": (sum(cosines) / max(1, len(cosines))) >= 0.80,
        }

    def _run_formal_vm_015ir3(self, expr: str) -> dict[str, Any]:
        """Section B: Execute composed mathematical AST via original 015G/015IR3 Formal VM + HRL Frontier."""
        if expr.lower() == "skills":
            return ir3.command("skills", self.rt.mem, self.rt.nt, self.rt.select, 4000000, 15)
        # First try 015G Parser + VM (supports composed multi-op ASTs like `(7+5)*3`, `2+3*4`!)
        ar = {**self.rt.g.PRIMS, **{k: len(v["params"]) for k, v in self.rt.mem.items()}}
        try:
            ast = self.rt.g.Parser(expr, ar, self.rt.nt).parse()
            val, vm_steps = self.rt.g.VM(self.rt.mem, self.rt.select, 4000000, 15).run(ast)
            if type(val) is int:
                return {"status": "ANSWER", "expression": expr, "answer": val, "vm_steps": vm_steps, "engine": "015G_015IR3_FORMAL_VM"}
        except Exception:
            pass
        # Fallback to 015IR3 command interface (for named procedures like `gcd(a,b)` if acquired)
        res = ir3.command(expr, self.rt.mem, self.rt.nt, self.rt.select, 4000000, 15)
        if res.get("status") in ("ANSWER", "OK"):
            return res
        raise c21.Blocked(f"UNSUPPORTED_EXPRESSION: `{expr}` ({res.get('reason', 'operator/procedure not acquired in 015IR3 formal_memory')})")

    def _execute_contract(
        self,
        name: str,
        state: dict[str, Any],
        ev: dict[str, Any],
        scope_state: ConversationalScopeState,
        *,
        inject_faulty_capability: str | None = None,
    ) -> Any:
        if inject_faulty_capability == name:
            # Diagnostic test hook: simulate a capability returning an unaligned/contradicted answer
            # so Cognitive Verification (Section C) must catch, reject, and trigger HRL replanning!
            ev["injected_fault"] = True
            return {"status": "UNVERIFIED_STUB", "unrelated_payload": "unrelated_text_not_matching_objective"}

        if name == "evidence_lookup_015ir3":
            scope = str(state["scope"])
            sources = list(state["sources"])
            found: dict[str, dict[str, Any]] = {}
            for src in sources:
                events, val, conflict = self.lookup_evidence(scope, src)
                found[src] = {"events": events, "value": val, "quarantined_conflict": conflict}
            ev["015ir3_lookup_count"] = len(sources)
            return found

        if name == "epistemic_aggregate_015ir3":
            cert = state["certified_evidence"]
            outcomes: list[int] = []
            quarantined: list[str] = []
            for src, info in cert.items():
                if info["quarantined_conflict"]:
                    quarantined.append(src)
                    outcomes.append(ir3.UNKNOWN)
                elif info["value"] is None:
                    outcomes.append(ir3.UNKNOWN)
                else:
                    outcomes.append(ir3.POS if info["value"] == 2 else ir3.NEG)
            verdict = ir3.aggregate(outcomes)
            label = {ir3.POS: "POSITIVE", ir3.NEG: "NEGATIVE", ir3.UNKNOWN: "UNKNOWN"}[verdict]
            return {"verdict": label, "code": verdict, "quarantined_sources": quarantined, "outcomes": outcomes}

        if name == "formal_vm_015ir3":
            res = self._run_formal_vm_015ir3(str(state["math_expression"]))
            if isinstance(res, dict) and isinstance(res.get("answer"), int):
                scope_state.last_math_answer = int(res["answer"])
                self.record_evidence(scope_state.scope, f"math:{state['math_expression']}", 2, f"answer={res['answer']}")
            return res

        if name == "cartography_probe_019r1":
            return self.run_019r1_cartography_probe(seed=int(state.get("cartography_seed", 190191)), max_pairs=12)

        if name == "advisory_grounder":
            text = str(state["raw_text"])
            gr = self._get_advisory_grounder()
            if gr is None:
                raise c21.Blocked("advisory_grounder unavailable")
            import nexus071r4r14_engine as eng14
            graph = eng14.ground_long_document(gr, eng14.split_sentences_robust(text))
            ev["advisory_edges"] = len(getattr(graph, "edges", []))
            return graph

        if name == "typed_world_073a":
            text = str(state["raw_text"])
            hyp = state["semantic_hypothesis"]
            out = world73a.build_and_simulate_typed_world(text, hyp, scope_state.wm_store)
            if not out:
                raise c21.Blocked("typed_world_073a could not ground quantities")
            return out

        if name == "modus_tollens_deduce":
            text = str(state["raw_text"])
            m_rule = re.search(r"\b(?:every|all)\s+([A-Za-z0-9\s\-]+?)\s+(?:possess(?:es)?|has|have|wear(?:s)?|carry|carries|hold(?:s)?)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;]", text, flags=re.I)
            m_neg = re.search(r"\b([A-Z][a-z]+)\s+(?:does\s+not|doesn't|never)\s+(?:possess|have|wear|carry|hold)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;\?]", text)
            if m_rule and m_neg:
                subj_cls = m_rule.group(1).strip()
                prop_req = m_rule.group(2).strip().lower()
                ent = m_neg.group(1).strip()
                prop_neg = m_neg.group(2).strip().lower()
                if prop_req in prop_neg or prop_neg in prop_req:
                    self.record_evidence(scope_state.scope, f"deduction:{ent}", 16, f"not_{subj_cls}")
                    return {
                        "entity": ent,
                        "class": subj_cls,
                        "rule": f"∀x ({subj_cls}(x) -> {prop_req}(x))",
                        "premise": f"¬{prop_req}({ent})",
                        "conclusion": f"No — by Modus Tollens, {ent} CANNOT be a {subj_cls}.",
                    }
            raise c21.Blocked("no modus tollens structure found")

        if name == "dag_planner_050":
            text = str(state["raw_text"])
            prob = ws71.build_working_state_071(text).dag_spec
            if prob is None:
                raise c21.Blocked("not a DAG scheduling problem")
            res = dag050.solve_dag_problem(prob)
            if not res or not res.get("feasible"):
                raise c21.Blocked("DAG schedule infeasible")
            return res

        if name == "causal_scm_069":
            text = str(state["raw_text"])
            parsed = scm069.parse_general_scm(text)
            if parsed is None:
                raise c21.Blocked("SCM representation unavailable")
            solved = scm069.solve_general_scm(parsed)
            return scm069.format_general_scm_answer(solved, parsed)

        raise c21.Blocked(f"capability `{name}` precondition not satisfied")

    def verify_objective_result(
        self,
        obj_text: str,
        goal: str,
        result: Any,
        scope_state: ConversationalScopeState,
    ) -> tuple[bool, str]:
        """Section C: Separate execution success from cognitive correctness & objective relevance."""
        if result is None:
            return False, "Empty result"
        if isinstance(result, dict) and result.get("status") == "UNVERIFIED_STUB":
            return False, "Result failed objective relevance & grounding check (unverified stub)"

        lo_obj = obj_text.lower()
        if goal == "formal_answer":
            if not isinstance(result, dict) or (result.get("status") not in ("ANSWER", "OK")):
                return False, "Formal VM did not produce a verified answer"
            return True, "Verified by 015IR3/015G Formal VM + Frozen HRL Frontier"

        if goal == "dag_schedule":
            if not isinstance(result, dict) or not result.get("feasible") or not result.get("json_compact"):
                return False, "DAG schedule failed feasibility verification"
            return True, "Verified feasible non-overlapping DAG schedule"

        if goal == "causal_verdict":
            if not isinstance(result, str) or not result.strip():
                return False, "Causal SCM produced empty verdict"
            return True, "Verified by 069 SCM logical world filter"

        if goal == "logical_verdict":
            if not isinstance(result, dict) or not result.get("conclusion"):
                return False, "Logical deduction missing grounded conclusion"
            # Verify entity mentioned in deduction actually relates to this specific objective!
            ent = str(result.get("entity", "")).lower()
            if ent and ent not in lo_obj and not any(w in lo_obj for w in ("authorized", "member", "seal", "modus", "valid")):
                return False, f"Modus Tollens conclusion about `{ent}` does not answer objective `{obj_text[:60]}`"
            return True, "Verified Modus Tollens deduction aligned with objective"

        if goal == "world_state_answer":
            if not isinstance(result, dict):
                return False, "World state result malformed"
            steps = result.get("steps") or []
            if not steps:
                return False, "World state produced no grounded computation steps"
            # Reject unresolved anaphoric reference ("multiply that by 5") in a fresh/isolated scope with no prior result!
            if re.search(r"\b(?:multiply|add|subtract|divide)\s+(?:that|it|the\s+result|previous|ans)\b", lo_obj) and scope_state.last_math_answer is None and len(scope_state.turns) == 0:
                return False, "Unresolved demonstrative reference (`that`/`it`) with no prior result in active scope"
            # Reject if objective asks for missing external/unprovided facts (e.g. weather/capital/unprovided data)
            if any(w in lo_obj for w in ("capital of", "population of", "weather", "unknown", "missing")) and not re.search(r"\d+", obj_text):
                return False, "Objective asks for information not grounded in supplied premises"
            return True, "Verified grounded typed-state world computation"

        if goal == "epistemic_verdict":
            if not isinstance(result, dict) or result.get("verdict") not in ("POSITIVE", "NEGATIVE", "UNKNOWN"):
                return False, "Epistemic aggregation verdict invalid"
            return True, "Verified by 015IR3 EvidenceMemory + OR aggregation"

        if goal == "cartography_report":
            if not isinstance(result, dict) or not result.get("compositional_geometry_verified"):
                return False, "019R1 compositional geometry check did not pass"
            return True, "Verified by 019R1 factorial cartography over frozen 005R6"

        return False, f"No verifier rule for goal `{goal}`"

    def _solve_single_objective(
        self,
        obj: dict[str, str],
        full_prompt: str,
        scope_state: ConversationalScopeState,
        *,
        mode: str = "neural",
        seed: int = 75101,
        extra_state: dict[str, Any] | None = None,
        inject_faulty_capability: str | None = None,
    ) -> dict[str, Any]:
        """Run 021R1 Frozen HRL Frontier composition + Cognitive Verification + Recovery for 1 objective."""
        obj_text = obj["text"]
        state: dict[str, Any] = {"raw_text": full_prompt, "objective_text": obj_text}
        if extra_state:
            state.update(extra_state)

        # Check mathematical expression extraction (distinguishing unsupported vs grounding failure)
        math_expr, unsup_reason = _extract_math_expression(obj_text, scope_state)
        if unsup_reason is not None:
            return {
                "id": obj["id"], "objective": obj_text,
                "status": "UNSUPPORTED_OPERATION", "answer": None,
                "reason": unsup_reason, "controller_calls": 0, "events": [],
            }
        if math_expr is not None:
            state["math_expression"] = math_expr
        if "cartography" in obj_text.lower() or obj_text.strip().lower().startswith("/cartography"):
            state["cartography_request"] = True
            state.setdefault("cartography_seed", 190191)

        candidate_goals = _candidate_goals_for_objective(obj_text, full_prompt, state)
        failed: set[str] = set()
        events: list[dict[str, Any]] = []
        rejected_attempts: list[dict[str, Any]] = []
        total_calls = 0
        r = self.rt.r9
        rng = random.Random(seed)

        for g_idx, goal in enumerate(candidate_goals):
            for cycle in range(6):
                if goal in state:
                    ok, v_reason = self.verify_objective_result(obj_text, goal, state[goal], scope_state)
                    if ok:
                        return {
                            "id": obj["id"], "objective": obj_text,
                            "status": "VERIFIED_RESOLVED", "resolved_goal": goal,
                            "answer": state[goal], "verification": v_reason,
                            "rejected_attempts": rejected_attempts,
                            "failed_capabilities": sorted(failed),
                            "controller_calls": total_calls, "events": events,
                        }
                    # Verification failed -> reject output, mark producer failed, let HRL replan!
                    rejected_attempts.append({"goal": goal, "reason": v_reason})
                    del state[goal]
                    for cap_n, _, cap_out in TRUNK_CATALOG_075R1:
                        if cap_out == goal:
                            failed.add(cap_n)
                    break

                catalog = list(TRUNK_CATALOG_075R1)
                rng.shuffle(catalog)
                ready, ids, target, edges, size = c21.graph(catalog, state, failed, goal, seed + 1009 * (g_idx * 10 + cycle))
                if not ready:
                    break

                predictions, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"075r1-{obj['id']}-{cycle}")
                total_calls += cc

                if mode == "neural":
                    choices = [(x["distance"], i) for i, x in enumerate(predictions) if 0 < x["distance"] < r.r7.UNREACH]
                    selected = min(choices)[1] if choices else None
                else:
                    selected = rng.randrange(len(ready))

                teacher_dist = {c[0]: r.r7.teacher(edges, ids[c[0]])[r.IDX[target]] for c in ready}
                ev: dict[str, Any] = {
                    "goal": goal, "cycle": cycle, "graph_size": size,
                    "ready": [c[0] for c in ready], "failed": sorted(failed),
                    "selected": None if selected is None else ready[selected][0],
                    "controller_calls": cc, "teacher_dist_diag": teacher_dist,
                }
                events.append(ev)
                if selected is None:
                    break

                cap_name, _, out_field = ready[selected]
                try:
                    state[out_field] = self._execute_contract(
                        cap_name, state, ev, scope_state, inject_faulty_capability=inject_faulty_capability
                    )
                    ev["produced"] = out_field
                except c21.Blocked as exc:
                    failed.add(cap_name)
                    ev["blocked"] = str(exc)
                    if "UNSUPPORTED_EXPRESSION" in str(exc):
                        return {
                            "id": obj["id"], "objective": obj_text,
                            "status": "UNSUPPORTED_OPERATION", "answer": None,
                            "reason": str(exc), "rejected_attempts": rejected_attempts,
                            "failed_capabilities": sorted(failed),
                            "controller_calls": total_calls, "events": events,
                        }

        return {
            "id": obj["id"], "objective": obj_text,
            "status": "MISSING_EVIDENCE" if any("not grounded" in x["reason"] for x in rejected_attempts) else "UNRESOLVED",
            "answer": None,
            "reason": rejected_attempts[-1]["reason"] if rejected_attempts else "No verified cognitive capability could resolve this objective from supplied evidence.",
            "rejected_attempts": rejected_attempts,
            "failed_capabilities": sorted(failed),
            "controller_calls": total_calls, "events": events,
        }

    def handle_turn(
        self,
        prompt: str,
        *,
        scope: str | None = None,
        mode: str = "neural",
        extra_state: dict[str, Any] | None = None,
        inject_faulty_capability: str | None = None,
    ) -> dict[str, Any]:
        """Single unified interactive entry point (Section G) — preserves all objectives & conversational scope."""
        t0 = time.perf_counter()
        scope_state = self.get_scope_state(scope)
        objectives = _extract_objectives_075r1(prompt, scope_state)

        results: list[dict[str, Any]] = []
        total_calls = 0
        for idx, obj in enumerate(objectives):
            res = self._solve_single_objective(
                obj, prompt, scope_state, mode=mode,
                seed=self.seed + len(scope_state.turns) * 997 + idx * 37,
                extra_state=extra_state,
                inject_faulty_capability=inject_faulty_capability,
            )
            results.append(res)
            total_calls += int(res["controller_calls"])

        resolved_n = sum(1 for r in results if r["status"] == "VERIFIED_RESOLVED")
        unresolved_texts = [r["objective"] for r in results if r["status"] != "VERIFIED_RESOLVED"]
        scope_state.unresolved_objectives = unresolved_texts

        if resolved_n == len(results):
            overall = "VERIFIED_RESOLVED"
        elif resolved_n > 0:
            overall = "PARTIALLY_RESOLVED"
        elif any(r["status"] == "UNSUPPORTED_OPERATION" for r in results):
            overall = "UNSUPPORTED_OPERATION"
        else:
            overall = "UNRESOLVED"

        report = {
            "version": "NEXUS-075R1",
            "scope": scope_state.scope,
            "mode": mode,
            "overall_status": overall,
            "resolved_count": resolved_n,
            "total_objectives": len(results),
            "objectives": results,
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }
        scope_state.turns.append({"prompt": prompt, "overall_status": overall, "resolved": resolved_n, "total": len(results)})
        self.last_turn_report = report
        return report
