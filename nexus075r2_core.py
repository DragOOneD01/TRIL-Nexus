"""NEXUS-075R2: Native Competence Binding, Genuine Verification & Recovery (Sections A–E).

Builds on the 015IR3 + 021R1 + 019R1 main trunk with:
  - A. Semantic-to-formal competence binding (`semantic_to_formal_bind` -> `formal_world_vm_015g`)
       executing grounded quantitative/temporal/transfer relations strictly through the
       original 015G/015IR3 Formal VM (zero replacement arithmetic engine).
  - B. Genuine evidence-based `CognitiveVerifier075R2` separating execution success,
       computation correctness, premise coverage, objective coverage, and contradictions.
  - C. Native representation-reconsideration recovery: returns diagnostic evidence to HRL
       composition and reconsiders the faulty input binding instead of blindly blacklisting
       the Formal VM competence.
  - D. Scoped conversational memory preserving verified premises, entity states, intermediate
       015G results, and unresolved objectives (never committing unverified claims).
  - E. Multi-objective preservation across turns without lexical dispatcher bloat.
"""
from __future__ import annotations

import copy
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
import nexus069_general_causal as scm069
import nexus071_working_state as ws71
import nexus073a_world as world73a
import nexus075r1_core as core75r1
import nexus075r2_binding_verifier as bv75r2

ROOT = Path(__file__).resolve().parent

# Bounded 12-contract catalog (12 + 2 = 14 <= 16 -> native 021R1 HRL Frontier size=16!)
TRUNK_CATALOG_075R2: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("evidence_lookup_015ir3", ("scope", "sources"), "certified_evidence"),
    ("epistemic_aggregate_015ir3", ("certified_evidence",), "epistemic_verdict"),
    ("formal_vm_015ir3", ("math_expression",), "formal_answer"),
    ("cartography_probe_019r1", ("cartography_request",), "cartography_report"),
    ("advisory_grounder", ("raw_text",), "semantic_hypothesis"),
    ("semantic_to_formal_bind", ("raw_text", "semantic_hypothesis"), "formal_binding"),
    ("formal_world_vm_015g", ("formal_binding",), "formal_world_answer"),
    ("typed_world_073a", ("raw_text", "semantic_hypothesis"), "world_state_answer"),
    ("modus_tollens_deduce", ("raw_text",), "logical_verdict"),
    ("dag_planner_050", ("raw_text",), "dag_schedule"),
    ("causal_scm_069", ("raw_text",), "causal_verdict"),
    ("skill_store_065", ("skill_query",), "skill_answer"),
)


def _apply_diagnostic_fault_to_binding(
    binding: bv75r2.TypedQuantitativeBinding,
    fault_kind: str,
) -> bv75r2.TypedQuantitativeBinding:
    """Test-only helper (Section F): creates a structurally valid but substantively faulty binding
    WITHOUT attaching any invalid/stub label so `CognitiveVerifier075R2` must detect the real error!"""
    fb = copy.deepcopy(binding)
    if fault_kind == "missing_operation" and len(fb.transitions) >= 2:
        fb.transitions = fb.transitions[:-1]
    elif fault_kind == "incorrect_quantity" and fb.initial_values:
        k0 = next(iter(fb.initial_values))
        fb.initial_values[k0] = max(1, fb.initial_values[k0] - 20)
    elif fault_kind == "incomplete_temporal" and fb.horizon > 1:
        fb.horizon = 1
    elif fault_kind == "incorrect_entity_binding" and len(fb.initial_values) >= 2:
        keys = list(fb.initial_values.keys())
        fb.initial_values[keys[0]], fb.initial_values[keys[1]] = fb.initial_values[keys[1]], fb.initial_values[keys[0]]
    return fb


def _candidate_goals_075r2(obj_text: str, full_prompt: str, state: dict[str, Any]) -> list[str]:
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

    # Prefer semantic-to-formal binding executed by original 015G Formal VM, then 073A typed world, then logical
    for g in ("formal_world_answer", "world_state_answer", "logical_verdict"):
        if g not in cands:
            cands.append(g)
    return cands


class Nexus075R2Core:
    """TRIL-Nexus Main Trunk (NEXUS-075R2): Native Competence Binding, Genuine Verification & Recovery."""

    def __init__(
        self,
        device: str = "cuda",
        checkpoints_dir: Path | None = None,
        seed: int = 75201,
    ):
        self.device_str = device if (device == "cuda" and torch.cuda.is_available()) else "cpu"
        self.checkpoints_dir = (checkpoints_dir or (ROOT / "runs")).resolve()
        self.seed = seed

        # 1. Exact historical 021R1 Runtime (005R6, 006, 007, 008, 009, 010, 015G formal_memory)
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

        # 2. Exact historical 015IR3 EvidenceMemory + Genuine Verifier + Scoped Memory
        self.evidence_memory = ir3.EvidenceMemory(mem010)
        self.verifier = bv75r2.CognitiveVerifier075R2(self.rt, self.evidence_memory)
        self.scopes: dict[str, bv75r2.ScopedCognitiveMemory075R2] = {}
        self.active_scope: str = "default"
        self._advisory_grounder: Any = None
        self.last_turn_report: dict[str, Any] = {}

    def get_scope_mem(self, scope: str | None = None) -> bv75r2.ScopedCognitiveMemory075R2:
        sc = scope or self.active_scope
        if sc not in self.scopes:
            self.scopes[sc] = bv75r2.ScopedCognitiveMemory075R2(scope=sc)
        return self.scopes[sc]

    def set_scope(self, scope: str) -> None:
        self.active_scope = scope.strip() or "default"
        self.get_scope_mem(self.active_scope)

    def abandon_unresolved(self, scope: str | None = None) -> int:
        sm = self.get_scope_mem(scope)
        n = len(sm.unresolved_objectives)
        sm.unresolved_objectives.clear()
        return n

    def _get_advisory_grounder(self) -> Any:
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

    def run_019r1_cartography_probe(self, seed: int = 190191, max_pairs: int = 12) -> dict[str, Any]:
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
        if expr.lower() == "skills":
            return ir3.command("skills", self.rt.mem, self.rt.nt, self.rt.select, 4000000, 15)
        try:
            val, vm_steps = bv75r2.eval_formal_vm_015g(self.rt, expr)
            return {"status": "ANSWER", "expression": expr, "answer": val, "vm_steps": vm_steps, "engine": "015G_015IR3_FORMAL_VM"}
        except Exception:
            pass
        res = ir3.command(expr, self.rt.mem, self.rt.nt, self.rt.select, 4000000, 15)
        if res.get("status") in ("ANSWER", "OK"):
            return res
        raise c21.Blocked(f"UNSUPPORTED_EXPRESSION: `{expr}` ({res.get('reason', 'not supported in 015IR3 formal_memory')})")

    def _execute_contract(
        self,
        name: str,
        state: dict[str, Any],
        ev: dict[str, Any],
        scope_mem: bv75r2.ScopedCognitiveMemory075R2,
        *,
        revision_round: int = 0,
        inject_binding_fault: str | None = None,
    ) -> Any:
        if name == "evidence_lookup_015ir3":
            scope = str(state["scope"])
            sources = list(state["sources"])
            return {src: {"events": (r := self.evidence_memory.lookup(scope, src))[0], "value": r[1], "quarantined_conflict": r[2]} for src in sources}

        if name == "epistemic_aggregate_015ir3":
            cert = state["certified_evidence"]
            outcomes, quarantined = [], []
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
            return self._run_formal_vm_015ir3(str(state["math_expression"]))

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

        if name == "semantic_to_formal_bind":
            text = str(state["raw_text"])
            hyp = state["semantic_hypothesis"]
            origin = "reconsidered_binding" if revision_round > 0 else "primary_grounding"
            binding = bv75r2.extract_typed_quantitative_binding(text, scope_mem, hyp, origin=origin)
            if not binding.initial_values or not binding.transitions:
                raise c21.Blocked("no grounded quantitative transitions for 015G Formal VM")
            # Inject substantive fault ONLY on round 0 (never labeled as faulty!) to test real verification & recovery
            if revision_round == 0 and inject_binding_fault is not None:
                binding = _apply_diagnostic_fault_to_binding(binding, inject_binding_fault)
            ev["bound_entities"] = list(binding.initial_values.keys())
            ev["bound_transitions"] = len(binding.transitions)
            ev["bound_horizon"] = binding.horizon
            return binding

        if name == "formal_world_vm_015g":
            binding = state["formal_binding"]
            out = bv75r2.execute_binding_via_015g_vm(self.rt, binding)
            if not out.get("executed"):
                raise c21.Blocked(str(out.get("reason", "015G Formal VM execution failed")))
            ev["vm_steps"] = out["total_vm_steps"]
            ev["vm_ops"] = len(out["vm_trace"])
            return out

        if name == "typed_world_073a":
            text = str(state["raw_text"])
            hyp = state["semantic_hypothesis"]
            out = world73a.build_and_simulate_typed_world(text, hyp, scope_mem.wm_store)
            if not out:
                raise c21.Blocked("typed_world_073a could not ground quantities")
            return out

        if name == "modus_tollens_deduce":
            text = str(state["raw_text"])
            m_rule = re.search(r"\b(?:every|all)\s+([A-Za-z0-9\s\-]+?)\s+(?:possess(?:es)?|has|have|wear(?:s)?|carry|carries|hold(?:s)?)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;]", text, flags=re.I)
            m_neg = re.search(r"\b([A-Z][a-z]+)\s+(?:does\s+not|doesn't|never)\s+(?:possess|have|wear|carry|hold)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z0-9\s\-]+?)[\.\,\;\?]", text)
            if m_rule and m_neg:
                subj_cls, prop_req = m_rule.group(1).strip(), m_rule.group(2).strip().lower()
                ent, prop_neg = m_neg.group(1).strip(), m_neg.group(2).strip().lower()
                if prop_req in prop_neg or prop_neg in prop_req:
                    return {
                        "entity": ent, "class": subj_cls,
                        "rule": f"∀x ({subj_cls}(x) -> {prop_req}(x))",
                        "premise": f"¬{prop_req}({ent})",
                        "conclusion": f"No — by Modus Tollens, {ent} CANNOT be a {subj_cls}.",
                    }
            raise c21.Blocked("no modus tollens structure found")

        if name == "dag_planner_050":
            prob = ws71.build_working_state_071(str(state["raw_text"])).dag_spec
            if prob is None:
                raise c21.Blocked("not a DAG scheduling problem")
            res = dag050.solve_dag_problem(prob)
            if not res or not res.get("feasible"):
                raise c21.Blocked("DAG schedule infeasible")
            return res

        if name == "causal_scm_069":
            parsed = scm069.parse_general_scm(str(state["raw_text"]))
            if parsed is None:
                raise c21.Blocked("SCM representation unavailable")
            return scm069.format_general_scm_answer(scm069.solve_general_scm(parsed), parsed)

        raise c21.Blocked(f"capability `{name}` precondition not satisfied")

    def _commit_verified_to_memory(
        self,
        scope_mem: bv75r2.ScopedCognitiveMemory075R2,
        obj_text: str,
        goal: str,
        result: Any,
    ) -> None:
        """Section D: Commit ONLY verified conclusions & entity states into scoped memory + 015IR3 EvidenceMemory."""
        if goal == "formal_answer" and isinstance(result, dict) and isinstance(result.get("answer"), int):
            scope_mem.last_math_answer = int(result["answer"])
            self.evidence_memory.record(scope_mem.scope, f"math:{result.get('expression', obj_text[:24])}", 2, f"answer={result['answer']}")
        elif goal == "formal_world_answer" and isinstance(result, dict):
            for ent, val in result.get("final_values", {}).items():
                if isinstance(val, int):
                    scope_mem.verified_entity_values[ent] = val
                    self.evidence_memory.record(scope_mem.scope, f"entity:{ent}", 2, f"value={val}")
            if len(result.get("final_values", {})) == 1:
                scope_mem.last_math_answer = next(iter(result["final_values"].values()))
        elif goal == "logical_verdict" and isinstance(result, dict) and result.get("entity"):
            self.evidence_memory.record(scope_mem.scope, f"deduction:{result['entity']}", 16, f"not_{result.get('class', 'member')}")
        scope_mem.verified_conclusions.append({"objective": obj_text, "goal": goal, "verified": True})

    def _solve_single_objective(
        self,
        obj: dict[str, str],
        full_prompt: str,
        scope_mem: bv75r2.ScopedCognitiveMemory075R2,
        *,
        mode: str = "neural",
        seed: int = 75201,
        extra_state: dict[str, Any] | None = None,
        inject_binding_fault: str | None = None,
    ) -> dict[str, Any]:
        """Run 021R1 Frozen HRL composition -> Genuine Verification -> Representation-Reconsideration Recovery."""
        obj_text = obj["text"]
        # Adapt scope_mem for math expression extraction
        tmp_scope = core75r1.ConversationalScopeState(
            scope=scope_mem.scope, last_math_answer=scope_mem.last_math_answer,
            unresolved_objectives=list(scope_mem.unresolved_objectives),
        )
        math_expr, unsup_reason = core75r1._extract_math_expression(obj_text, tmp_scope)
        if unsup_reason is not None:
            return {
                "id": obj["id"], "objective": obj_text,
                "status": "UNSUPPORTED_OPERATION", "answer": None,
                "reason": unsup_reason, "controller_calls": 0, "events": [],
                "recovery_trace": [],
            }

        base_state: dict[str, Any] = {"raw_text": full_prompt, "objective_text": obj_text}
        if extra_state:
            base_state.update(extra_state)
        if math_expr is not None:
            base_state["math_expression"] = math_expr
        if "cartography" in obj_text.lower() or obj_text.strip().lower().startswith("/cartography"):
            base_state["cartography_request"] = True
            base_state.setdefault("cartography_seed", 190191)

        candidate_goals = _candidate_goals_075r2(obj_text, full_prompt, base_state)
        events: list[dict[str, Any]] = []
        recovery_trace: list[dict[str, Any]] = []
        total_calls = 0
        r = self.rt.r9
        rng = random.Random(seed)

        # Bounded recovery over revision rounds (round 0 = primary representation; round 1 = reconsidered representation!)
        failed: set[str] = set()
        for g_idx, goal in enumerate(candidate_goals):
            for revision_round in range(2):
                state = dict(base_state)
                round_failed = set(failed)
                for cycle in range(6):
                    if goal in state:
                        vrep = self.verifier.verify(obj_text, full_prompt, goal, state[goal], scope_mem)
                        if vrep["verified"]:
                            self._commit_verified_to_memory(scope_mem, obj_text, goal, state[goal])
                            return {
                                "id": obj["id"], "objective": obj_text,
                                "status": "VERIFIED_RESOLVED", "resolved_goal": goal,
                                "answer": state[goal], "verification": vrep,
                                "recovery_trace": recovery_trace,
                                "revision_round": revision_round,
                                "controller_calls": total_calls, "events": events,
                            }

                        # Section C: Verification detected substantive error!
                        # DO NOT blindly blacklist `formal_world_vm_015g` when the input representation was faulty!
                        recovery_trace.append({
                            "revision_round": revision_round,
                            "goal": goal,
                            "faulty_output": state[goal],
                            "verifier_report": vrep,
                            "action": "reconsider_representation" if (goal == "formal_world_answer" and revision_round == 0) else "try_alternate_competence",
                        })
                        if goal == "formal_world_answer" and revision_round == 0:
                            # Break inner loop to re-enter round 1 with reconsidered representation (preserving Formal VM!)
                            break
                        else:
                            for cap_n, _, cap_out in TRUNK_CATALOG_075R2:
                                if cap_out == goal:
                                    failed.add(cap_n)
                            break

                    catalog = list(TRUNK_CATALOG_075R2)
                    rng.shuffle(catalog)
                    ready, ids, target, edges, size = c21.graph(
                        catalog, state, round_failed, goal, seed + 1009 * (g_idx * 20 + revision_round * 7 + cycle)
                    )
                    if not ready:
                        break

                    predictions, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"075r2-{obj['id']}-{revision_round}-{cycle}")
                    total_calls += cc

                    if mode == "neural":
                        choices = [(x["distance"], i) for i, x in enumerate(predictions) if 0 < x["distance"] < r.r7.UNREACH]
                        selected = min(choices)[1] if choices else None
                    else:
                        selected = rng.randrange(len(ready))

                    teacher_dist = {c[0]: r.r7.teacher(edges, ids[c[0]])[r.IDX[target]] for c in ready}
                    ev: dict[str, Any] = {
                        "goal": goal, "revision_round": revision_round, "cycle": cycle,
                        "graph_size": size, "ready": [c[0] for c in ready],
                        "selected": None if selected is None else ready[selected][0],
                        "controller_calls": cc, "teacher_dist_diag": teacher_dist,
                    }
                    events.append(ev)
                    if selected is None:
                        break

                    cap_name, _, out_field = ready[selected]
                    try:
                        state[out_field] = self._execute_contract(
                            cap_name, state, ev, scope_mem,
                            revision_round=revision_round,
                            inject_binding_fault=inject_binding_fault,
                        )
                        ev["produced"] = out_field
                    except c21.Blocked as exc:
                        round_failed.add(cap_name)
                        ev["blocked"] = str(exc)
                        if "UNSUPPORTED_EXPRESSION" in str(exc):
                            return {
                                "id": obj["id"], "objective": obj_text,
                                "status": "UNSUPPORTED_OPERATION", "answer": None,
                                "reason": str(exc), "recovery_trace": recovery_trace,
                                "controller_calls": total_calls, "events": events,
                            }
                # Only retry revision_round=1 when round 0 actually executed `formal_world_answer` and failed verification
                if not (goal == "formal_world_answer" and revision_round == 0 and recovery_trace and recovery_trace[-1]["goal"] == "formal_world_answer"):
                    break

        return {
            "id": obj["id"], "objective": obj_text,
            "status": "MISSING_EVIDENCE" if any(x["verifier_report"].get("missing_or_unsupported") for x in recovery_trace) else "UNRESOLVED",
            "answer": None,
            "reason": recovery_trace[-1]["verifier_report"]["reason"] if recovery_trace else "No verified cognitive capability could resolve this objective.",
            "recovery_trace": recovery_trace,
            "controller_calls": total_calls, "events": events,
        }

    def handle_turn(
        self,
        prompt: str,
        *,
        scope: str | None = None,
        mode: str = "neural",
        extra_state: dict[str, Any] | None = None,
        inject_binding_fault: str | None = None,
    ) -> dict[str, Any]:
        """Single unified interactive entry point (Section F) preserving objectives & scoped memory."""
        t0 = time.perf_counter()
        scope_mem = self.get_scope_mem(scope)
        tmp_scope = core75r1.ConversationalScopeState(
            scope=scope_mem.scope, last_math_answer=scope_mem.last_math_answer,
            unresolved_objectives=list(scope_mem.unresolved_objectives),
        )
        objectives = core75r1._extract_objectives_075r1(prompt, tmp_scope)

        results: list[dict[str, Any]] = []
        total_calls = 0
        for idx, obj in enumerate(objectives):
            res = self._solve_single_objective(
                obj, prompt, scope_mem, mode=mode,
                seed=self.seed + len(scope_mem.turns) * 997 + idx * 37,
                extra_state=extra_state,
                inject_binding_fault=inject_binding_fault,
            )
            results.append(res)
            total_calls += int(res["controller_calls"])

        resolved_n = sum(1 for r in results if r["status"] == "VERIFIED_RESOLVED")
        # Section E: Retain prior unresolved objectives across turns unless resolved or superseded!
        newly_unresolved = [r["objective"] for r in results if r["status"] != "VERIFIED_RESOLVED"]
        if re.search(r"\b(?:unresolved|remaining|retry|resume)\b", prompt.lower()):
            scope_mem.unresolved_objectives = newly_unresolved
        else:
            for u in newly_unresolved:
                if u not in scope_mem.unresolved_objectives:
                    scope_mem.unresolved_objectives.append(u)

        if resolved_n == len(results):
            overall = "VERIFIED_RESOLVED"
        elif resolved_n > 0:
            overall = "PARTIALLY_RESOLVED"
        elif any(r["status"] == "UNSUPPORTED_OPERATION" for r in results):
            overall = "UNSUPPORTED_OPERATION"
        else:
            overall = "UNRESOLVED"

        report = {
            "version": "NEXUS-075R2",
            "scope": scope_mem.scope,
            "mode": mode,
            "overall_status": overall,
            "resolved_count": resolved_n,
            "total_objectives": len(results),
            "objectives": results,
            "retained_unresolved_in_scope": list(scope_mem.unresolved_objectives),
            "verified_entity_memory": dict(scope_mem.verified_entity_values),
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
        }
        scope_mem.turns.append({"prompt": prompt, "overall_status": overall, "resolved": resolved_n, "total": len(results)})
        self.last_turn_report = report
        return report
