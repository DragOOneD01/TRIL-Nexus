"""NEXUS-071R5R1B: Identity-Conservation + Restored Deductive Logic (`069` SCM + `070C` + Universal Modus Tollens) + HRL Composer."""
from __future__ import annotations

from pathlib import Path
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus021 as base21
import nexus021r1 as comp21
import nexus050_dag_planner as dag50
import nexus055_data_binder as binder55
import nexus065_skill_acquisition as acq65
import nexus069_general_causal as scm69
import nexus070c_recovery as rec70c
import nexus071_working_state as ws71
import nexus071r3_grounder as gr71r3
import nexus071r4_engine as eng71r4
import nexus071r4_relational_grounder as r4
import nexus071r4r14_engine as eng14
import nexus071r5_conservation_grounder as cons5
import nexus071r5r1_conservation_trainer as tr5r1

ROOT = Path(__file__).resolve().parent
SEED_071R5R1 = 715101

CATALOG_071R5R1: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("identity_conservation_world", ("working_state", "has_conservation_cue"), "conservation_result"),
    ("deductive_logic_world", ("working_state", "has_logic_cue"), "logic_result"),
    ("dag_schedule_compute", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_compute", ("working_state", "has_acquired_skill"), "skill_result"),
    ("local_tool_compute", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_open_research", ("working_state", "is_open_research"), "research_result"),
    ("grounded_verbalizer", ("working_state", "computed_results"), "final_answer"),
)
assert len(CATALOG_071R5R1) <= 14


def _build_light_doc_for_universal_mt(text: str) -> r4.RelationalDocumentGraph:
    """Build a non-truncated sentence/token container for domain-agnostic Universal Modus Tollens."""
    sents = eng14.split_sentences_robust(text)
    toks: list[str] = []
    sids: list[int] = []
    for si, s in enumerate(sents):
        st = gr71r3.tokenize_words(s)
        if si > 0 and toks:
            toks.append("[SEP]")
            sids.append(si)
        for tk in st:
            toks.append(tk)
            sids.append(si)
    return r4.RelationalDocumentGraph(
        sentences=sents, tokens=toks, sent_ids=sids,
        token_roles=["O"] * len(toks), sent_roles=["FACT_INITIAL"] * len(sents),
        sent_confs=[1.0] * len(sents), edges=[],
    )


class NativeCognitiveEngine071R5R1(eng71r4.NativeCognitiveEngine071R4):
    """Identity Conservation (`R5R1`) + Restored Deductive Logic (`069/070C/R4R14`) + Genuine 021R1 Composer + Frozen HRL."""

    def __init__(
        self,
        device: str = "cuda",
        allow_online: bool = True,
        ckpt_path: Path = tr5r1.DEFAULT_CKPT,
    ):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = ROOT / "runs" / "NEXUS-071R5R1-NATIVE"
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        self.conservation = cons5.NeuralConservationInterfaceR5(ckpt_path=ckpt_path, device=self.device_str)

        args = SimpleNamespace(
            device=self.device_str,
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=SEED_071R5R1,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R5R1)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn = None
        self.last_turn_trace = None

    def _hrl_select_r5r1(
        self,
        state: dict[str, Any],
        failed: set[str],
        goal: str,
        seed: int,
    ) -> tuple[str | None, dict[str, Any]]:
        ready, ids, target, edges, size = comp21.graph(list(CATALOG_071R5R1), state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071r5r1-{seed}")
        unreach = self.rt.r9.r7.UNREACH
        choices = [(p["distance"], i) for i, p in enumerate(preds) if 0 < p["distance"] < unreach]
        sel_idx = min(choices)[1] if choices else None
        sel_name = None if sel_idx is None else ready[sel_idx][0]
        return sel_name, {"ready": [c[0] for c in ready], "graph_size": size, "predictions": preds, "selected": sel_name, "calls": cc}

    def _run_deductive_r5r1(self, ws: ws71.WorkingState071) -> dict[str, Any] | None:
        raw = ws.original_prompt
        steps: list[str] = []
        if ws.scm_spec is not None:
            sol = scm69.solve_general_scm(ws.scm_spec, frontier=None)
            steps.append(scm69.format_general_scm_answer(sol, ws.scm_spec))
        for h in rec70c.try_partial_modus_tollens_recovery(raw, ws.ledger):
            if h["proof"] not in steps:
                steps.append(h["proof"])
        light_doc = _build_light_doc_for_universal_mt(raw)
        for pr in eng14.universal_modus_tollens_from_doc(light_doc):
            if pr not in steps:
                steps.append(pr)
        return {"kind": "deductive_logic", "verified": True, "steps": steps} if steps else None

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        cg = self.conservation.ground_text(raw)

        state: dict[str, Any] = {"working_state": ws}
        has_cons = any(e.rel in ("INIT_QTY", "SOURCE_OF", "TARGET_OF", "AMOUNT_OF") for e in cg.edges)
        low = raw.lower()
        has_logic = (
            ws.scm_spec is not None
            or any(w in low for w in ("if ", "whenever ", "every ", "all ", "does not ", "not "))
        )
        if ws.dag_spec is not None:
            state["has_dag_spec"] = True
        if ws.has_acquired_skill_match:
            state["has_acquired_skill"] = True
        if ws.local_paths:
            state["has_local_tool_req"] = True
        if has_cons and ws.dag_spec is None:
            state["has_conservation_cue"] = True
        if has_logic and ws.dag_spec is None:
            state["has_logic_cue"] = True
        if len(state) == 1:
            state["is_open_research"] = True

        computed_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        total_calls = 0

        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_conservation_cue", "conservation_result"),
            ("has_logic_cue", "logic_result"),
            ("is_open_research", "research_result"),
        ]
        active_goals = [g for k, g in producer_goals if k in state]

        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select_r5r1(state, failed, goal=g, seed=SEED_071R5R1 + gi * 97)
            total_calls += p_ev["calls"]
            if sel_name is None:
                continue

            res_obj: dict[str, Any] | None = None
            if sel_name == "dag_schedule_compute":
                sched = dag50.solve_dag_problem(ws.dag_spec)
                res_obj = {"kind": "dag_schedule", "verified": bool(sched.get("feasible")), "steps": [sched.get("json_compact") or sched.get("reason", "")]}
            elif sel_name == "acquired_skill_compute":
                ex = acq65.execute_acquired_formula_offline(raw, self.skill_store)
                if ex:
                    res_obj = {"kind": "acquired_skill", "verified": True, "steps": [f"`{ex['skill_name']}` ({ex['expression']}): **{ex['lhs']} = {ex['result']}**"]}
            elif sel_name == "local_tool_compute":
                res_obj = self._run_local_tool(ws)
            elif sel_name == "identity_conservation_world":
                exec_res = cons5.execute_conservation_graph(cg)
                if exec_res.get("ok") or exec_res.get("steps"):
                    lines: list[str] = []
                    if exec_res.get("coref"):
                        lines.append("• **Resolved Coreference**: " + ", ".join(exec_res["coref"]))
                    for st in exec_res.get("steps", []):
                        lines.append(f"• {st}")
                    if exec_res.get("state"):
                        final_str = ", ".join(f"**{k} = {v:g} {exec_res.get('item', '')}**".strip() for k, v in exec_res["state"].items())
                        lines.append(f"• **Final State**: {final_str}")
                    if exec_res.get("recovered", 0) > 0:
                        lines.append(f"• *008-style Soft Recovery applied {exec_res['recovered']} time(s) to preserve donor != recipient.*")
                    if exec_res.get("errors"):
                        lines.append("• **Verification Errors**: " + "; ".join(exec_res["errors"]))
                    res_obj = {"kind": "identity_conservation", "verified": bool(exec_res.get("conserved")), "steps": lines}
            elif sel_name == "deductive_logic_world":
                res_obj = self._run_deductive_r5r1(ws)
            elif sel_name == "alien_space_open_research":
                res_obj = self._run_alien_space(ws, use_web=use_web)

            if res_obj is not None and res_obj.get("steps"):
                state[g] = res_obj
                computed_results.append({"contract": sel_name, **res_obj})
            else:
                failed.add(sel_name)

        state["computed_results"] = computed_results
        sel_name, p_ev = self._hrl_select_r5r1(state, failed, goal="final_answer", seed=SEED_071R5R1 + 500)
        total_calls += p_ev["calls"]
        if sel_name == "grounded_verbalizer" and computed_results:
            if len(computed_results) == 1 and computed_results[0]["kind"] == "dag_schedule":
                ans_text = computed_results[0]["steps"][0]
            else:
                out_lines: list[str] = []
                for cr in computed_results:
                    out_lines.extend(cr["steps"])
                ans_text = "\n".join(out_lines)
        else:
            ans_text = "[NEXUS-071R5R1 | Explicit Uncertainty] Could not establish verified conservation bindings or logical deductions."

        contracts_used = [cr["contract"] for cr in computed_results]
        edge_dump = [
            {"rel": e.rel, "head": f"{e.head_tok}[{e.head_idx}]", "dep": f"{e.dep_tok}[{e.dep_idx}]", "conf": e.conf}
            for e in cg.edges
        ]
        return {
            "version": "NEXUS-071R5R1",
            "route": "NEXUS071R5R1::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if (computed_results and all(c.get("verified") for c in computed_results)) else "UNCERTAIN",
            "verified": bool(computed_results and all(c.get("verified") for c in computed_results)),
            "edges_count": len(cg.edges),
            "edges": edge_dump,
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": ans_text,
        }
