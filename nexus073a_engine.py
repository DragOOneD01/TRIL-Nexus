"""NEXUS-073A: Native Competence Consolidation Engine (Baseline NEXUS-071R4R14 + Typed-State Invariant).

Preserves all 4 functional competencies from NEXUS-071R4R14 (Causal SCM, DAG Scheduling, Part-Whole,
Universal Modus Tollens) and restores Temporal/Conditional state execution via `nexus073a_world`
under the genuine `nexus021.Runtime` + `nexus021r1.Composer` + Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`).
Zero neural retraining; zero web search on self-contained analytical problems; zero edits to prior versions.
"""
from __future__ import annotations

from pathlib import Path
import re
import time
from typing import Any

import nexus050_dag_planner as dag50
import nexus065_skill_acquisition as acq65
import nexus070c_recovery as rec70c
import nexus071_working_state as ws71
import nexus071r4r14_engine as eng14
import nexus073a_world as w73a

ROOT = Path(__file__).resolve().parent
SEED_073A = 730001


class NativeCognitiveEngine073A(eng14.NativeCognitiveEngine071R4R14):
    """NEXUS-071R4R14 baseline upgraded with generic Typed-State Invariant & R3 temporal/conditional execution."""

    def __init__(self, device: str = "cuda", allow_online: bool = True, ckpt_path: Path | None = None):
        super().__init__(device=device, allow_online=allow_online, ckpt_path=ckpt_path)
        self.out_root = ROOT / "runs" / "NEXUS-073A-NATIVE"
        self.out_root.mkdir(parents=True, exist_ok=True)

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Existing R4R13 1-bit relational grounder via sliding windows (zero retraining!)
        sentences = eng14.split_sentences_robust(raw)
        doc = eng14.ground_long_document(self.grounder, sentences)

        # 2. Shared Working State & Objective Ledger
        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        existing_obj_texts = {o.text.lower() for o in ws.ledger.objectives}
        for sent, s_role in zip(doc.sentences, doc.sent_roles):
            if s_role == "OBJECTIVE_REQUEST" and sent.lower() not in existing_obj_texts:
                ws.ledger.objectives.append(
                    rec70c.Objective070C(
                        obj_id=f"NOBJ-{len(ws.ledger.objectives) + 1}",
                        text=sent,
                        kind="NEURAL_OBJECTIVE",
                    )
                )
                existing_obj_texts.add(sent.lower())

        # 3. Capability readiness (never triggers web search on self-contained analytical problems!)
        state: dict[str, Any] = {"working_state": ws}
        has_quant_rel = (
            any(r in ("VALUE", "QUANTIFIER") for r in doc.token_roles)
            or any(e.rel in ("HAS_VALUE", "QUANTIFIES") for e in doc.edges)
            or bool(getattr(self.wm_store, "vars", None))
        )
        has_logic_rel = (
            ws.scm_spec is not None
            or any(sr in ("CONDITIONAL_RULE", "OBSERVATION_REPORT") for sr in doc.sent_roles)
            or any(e.rel in ("COND_TO", "NEGATES", "REPORTS_STATE") for e in doc.edges)
            or any(t.lower() in ("every", "all", "if", "whenever", "unless", "not", "never") for t in doc.tokens)
        )
        if ws.dag_spec is not None:
            state["has_dag_spec"] = True
        if ws.has_acquired_skill_match:
            state["has_acquired_skill"] = True
        if ws.local_paths:
            state["has_local_tool_req"] = True
        if has_quant_rel and ws.dag_spec is None:
            state["has_quantities"] = True
        if has_logic_rel:
            state["has_conditional_rules"] = True
        if len(state) == 1:
            state["is_open_research"] = True

        computed_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        trace: list[dict[str, Any]] = []
        total_calls = 0
        quant_res: dict[str, Any] | None = None

        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_quantities", "quant_result"),
            ("has_conditional_rules", "logic_result"),
            ("is_open_research", "research_result"),
        ]
        active_goals = [g for k, g in producer_goals if k in state]

        # Stage 1: Genuine NEXUS-021R1 Composer + Frozen HRL Frontier selects & composes competencies
        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select(state, failed, goal=g, seed=SEED_073A + gi * 97)
            total_calls += p_ev["calls"]
            if sel_name is None:
                trace.append({"stage": f"select_{g}", **p_ev})
                continue

            res_obj: dict[str, Any] | None = None
            if sel_name == "dag_schedule_compute":
                sched = dag50.solve_dag_problem(ws.dag_spec)
                res_obj = {
                    "kind": "dag_schedule",
                    "verified": bool(sched.get("feasible")),
                    "steps": [sched.get("json_compact") or sched.get("reason", "")],
                }
            elif sel_name == "acquired_skill_compute":
                ex = acq65.execute_acquired_formula_offline(raw, self.skill_store)
                if ex:
                    res_obj = {
                        "kind": "acquired_skill",
                        "verified": True,
                        "steps": [f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**"],
                    }
            elif sel_name == "local_tool_compute":
                res_obj = self._run_local_tool(ws)
            elif sel_name == "relational_grounded_world":
                quant_res = w73a.build_and_simulate_typed_world(raw, doc, self.wm_store)
                if quant_res is not None:
                    for disc in quant_res.get("discrepancies", []):
                        ws.contradictions.append(disc)
                res_obj = quant_res
            elif sel_name == "deductive_logic_world":
                res_obj = self._run_deductive_logic(ws, doc, quant_res)
            elif sel_name == "alien_space_open_research":
                res_obj = self._run_alien_space(ws, use_web=use_web)

            if res_obj is not None and res_obj.get("steps"):
                state[g] = res_obj
                computed_results.append({"contract": sel_name, **res_obj})
                trace.append({"stage": f"exec_{sel_name}", "produced": g, "verified": res_obj.get("verified"), **p_ev})
            else:
                failed.add(sel_name)
                trace.append({"stage": f"exec_{sel_name}", "produced": None, "failed": True, **p_ev})

        # Stage 2: HRL Composer plans `contradiction_revision -> grounded_verbalizer -> final_answer`
        state["computed_results"] = computed_results
        for si in range(3):
            if "final_answer" in state:
                break
            sel_name, p_ev = self._hrl_select(state, failed, goal="final_answer", seed=SEED_073A + 500 + si * 31)
            total_calls += p_ev["calls"]
            if sel_name == "contradiction_revision":
                for c in ws.contradictions:
                    ws.revisions.append(c["revision"])
                state["revised_results"] = {
                    "computed": computed_results,
                    "contradictions": ws.contradictions,
                    "revisions": ws.revisions,
                }
                trace.append({"stage": "contradiction_revision", "contradictions": len(ws.contradictions), **p_ev})
            elif sel_name == "grounded_verbalizer":
                if len(computed_results) == 1 and computed_results[0]["kind"] == "dag_schedule":
                    ans_text = computed_results[0]["steps"][0]
                elif computed_results:
                    out_lines: list[str] = []
                    for cr in computed_results:
                        out_lines.extend(cr["steps"])
                        if cr.get("coref_chains"):
                            out_lines.append("• **Cross-Sentence Coreference**: " + "; ".join(cr["coref_chains"]))
                        if cr.get("binding_warnings"):
                            out_lines.append("• **Binding Uncertainty Warnings**: " + "; ".join(cr["binding_warnings"]))
                    if ws.revisions:
                        out_lines.append("• **Contradiction Detected & Assumption Revised**:")
                        for rv in ws.revisions:
                            out_lines.append(f"  - {rv}")
                    combined_text = "\n".join(out_lines)
                    ans_toks = rec70c._content_tokens(combined_text)
                    unresolved = []
                    if len(ws.ledger.objectives) >= 2:
                        for idx, o in enumerate(ws.ledger.objectives, 1):
                            o_toks = rec70c._content_tokens(o.text)
                            overlap = len(o_toks & ans_toks) / max(1, len(o_toks))
                            has_num = bool(re.search(rf"(?:^|\n)\s*{idx}\.", combined_text))
                            if not has_num and overlap < 0.25 and not o.partial_answer:
                                unresolved.append(o)
                    if unresolved:
                        out_lines.append("\n• **Unresolved Objectives (Explicit Uncertainty)**:")
                        for uo in unresolved:
                            out_lines.append(f"  - [{uo.obj_id}]: {uo.text}")
                    ans_text = "\n".join(out_lines)
                else:
                    obj_lines = "\n".join(f"  - [{o.obj_id}]: {o.text}" for o in ws.ledger.objectives)
                    ans_text = (
                        f"[NEXUS-073A Native Competence Consolidation | Explicit Uncertainty]\n"
                        f"Could not establish verified typed-state bindings or logical deductions for:\n{obj_lines}"
                    )
                state["final_answer"] = ans_text
                trace.append({"stage": "grounded_verbalizer", "produced": "final_answer", **p_ev})
            else:
                break

        contracts_used = [cr["contract"] for cr in computed_results]
        out = {
            "version": "NEXUS-073A",
            "route": "NEXUS073A::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if computed_results else "UNCERTAIN",
            "verified": bool(computed_results and all(cr.get("verified") for cr in computed_results)),
            "contracts_composed": contracts_used,
            "sentences_parsed": len(sentences),
            "relational_graph": doc.to_summary(),
            "relational_edges_count": len(doc.edges),
            "contradictions_detected": len(ws.contradictions),
            "revisions": ws.revisions,
            "objective_count": len(ws.ledger.objectives),
            "controller_calls": total_calls,
            "trace": trace,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": str(state.get("final_answer", "")),
        }
        self.prev_user_turn = raw
        self.last_turn_trace = {"question": raw, "route": out["route"], "verdict": out["verdict"]}
        return out
