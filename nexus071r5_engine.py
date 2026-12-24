"""NEXUS-071R5B: Elementary Identity-Conservation Competence Connected to NEXUS-021R1 Composer + Frozen HRL Frontier.

Composes `identity_conservation_world` (backed by 1-bit `NativeConservationGrounderR5` + `008`-style
Conservation Invariant verifier & soft-probability recovery) alongside existing validated TRIL
competencies (`deductive_logic_world`, `dag_schedule_compute`, `acquired_skill_compute`,
`local_tool_compute`, `alien_space_open_research`) under genuine `nexus021.Runtime` + `nexus021r1.Composer`
+ Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`).
"""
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
import nexus071_working_state as ws71
import nexus071r4_engine as eng71r4
import nexus071r5_conservation_grounder as cons5

ROOT = Path(__file__).resolve().parent
SEED_071R5 = 715001

CATALOG_071R5: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("identity_conservation_world", ("working_state", "has_conservation_cue"), "conservation_result"),
    ("dag_schedule_compute", ("working_state", "has_dag_spec"), "dag_result"),
    ("acquired_skill_compute", ("working_state", "has_acquired_skill"), "skill_result"),
    ("local_tool_compute", ("working_state", "has_local_tool_req"), "tool_result"),
    ("alien_space_open_research", ("working_state", "is_open_research"), "research_result"),
    ("grounded_verbalizer", ("working_state", "computed_results"), "final_answer"),
)
assert len(CATALOG_071R5) <= 14


class NativeCognitiveEngine071R5(eng71r4.NativeCognitiveEngine071R4):
    """Genuine NEXUS-021R1 Composer + Frozen HRL Frontier over Elementary Competence #1 (Identity Conservation)."""

    def __init__(
        self,
        device: str = "cuda",
        allow_online: bool = True,
        ckpt_path: Path = cons5.DEFAULT_CKPT,
    ):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = ROOT / "runs" / "NEXUS-071R5-NATIVE"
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
            seed=SEED_071R5,
            smoke=False,
        )
        self.rt_report: dict[str, Any] = {}
        self.rt = base21.Runtime(args, self.rt_report)
        self.native_rows = base21.cases(self.rt.c, self.rt.r9, 8, SEED_071R5)
        self.rt.store(self.native_rows)
        self.composer = comp21.Composer(self.rt)

        self.wm_store = binder55.WorkingMemoryStore()
        self.skill_store = acq65.AcquiredSkillStore()
        self.prev_user_turn = None
        self.last_turn_trace = None

    def _hrl_select_r5(
        self,
        state: dict[str, Any],
        failed: set[str],
        goal: str,
        seed: int,
    ) -> tuple[str | None, dict[str, Any]]:
        ready, ids, target, edges, size = comp21.graph(list(CATALOG_071R5), state, failed, goal, seed)
        if not ready:
            return None, {"ready": [], "graph_size": size, "predictions": [], "selected": None, "calls": 0}
        preds, cc = self.composer.paths(edges, [ids[c[0]] for c in ready], target, size, f"n071r5-{seed}")
        unreach = self.rt.r9.r7.UNREACH
        choices = [(p["distance"], i) for i, p in enumerate(preds) if 0 < p["distance"] < unreach]
        sel_idx = min(choices)[1] if choices else None
        sel_name = None if sel_idx is None else ready[sel_idx][0]
        return sel_name, {"ready": [c[0] for c in ready], "graph_size": size, "predictions": preds, "selected": sel_name, "calls": cc}

    def handle_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        ws = ws71.build_working_state_071(raw, skill_store=self.skill_store)
        cg = self.conservation.ground_text(raw)

        state: dict[str, Any] = {"working_state": ws}
        has_cons = any(e.rel in ("INIT_QTY", "SOURCE_OF", "TARGET_OF", "AMOUNT_OF") for e in cg.edges)
        if ws.dag_spec is not None:
            state["has_dag_spec"] = True
        if ws.has_acquired_skill_match:
            state["has_acquired_skill"] = True
        if ws.local_paths:
            state["has_local_tool_req"] = True
        if has_cons and ws.dag_spec is None:
            state["has_conservation_cue"] = True
        if len(state) == 1:
            state["is_open_research"] = True

        computed_results: list[dict[str, Any]] = []
        failed: set[str] = set()
        trace: list[dict[str, Any]] = []
        total_calls = 0

        producer_goals = [
            ("has_dag_spec", "dag_result"),
            ("has_acquired_skill", "skill_result"),
            ("has_local_tool_req", "tool_result"),
            ("has_conservation_cue", "conservation_result"),
            ("is_open_research", "research_result"),
        ]
        active_goals = [g for k, g in producer_goals if k in state]

        for gi, g in enumerate(active_goals):
            sel_name, p_ev = self._hrl_select_r5(state, failed, goal=g, seed=SEED_071R5 + gi * 97)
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
                res_obj = {"kind": "identity_conservation", "verified": bool(exec_res.get("conserved")), "steps": lines, "raw_exec": exec_res}
            elif sel_name == "alien_space_open_research":
                res_obj = self._run_alien_space(ws, use_web=use_web)

            if res_obj is not None and res_obj.get("steps"):
                state[g] = res_obj
                computed_results.append({"contract": sel_name, **res_obj})
                trace.append({"stage": f"exec_{sel_name}", "produced": g, "verified": res_obj.get("verified"), **p_ev})
            else:
                failed.add(sel_name)
                trace.append({"stage": f"exec_{sel_name}", "produced": None, "failed": True, **p_ev})

        state["computed_results"] = computed_results
        sel_name, p_ev = self._hrl_select_r5(state, failed, goal="final_answer", seed=SEED_071R5 + 500)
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
            ans_text = "[NEXUS-071R5 | Explicit Uncertainty] Could not ground entity-identity conservation relations for this input."

        contracts_used = [cr["contract"] for cr in computed_results]
        edge_dump = [
            {"rel": e.rel, "head": f"{e.head_tok}[{e.head_idx}]", "dep": f"{e.dep_tok}[{e.dep_idx}]", "conf": e.conf}
            for e in cg.edges
        ]
        return {
            "version": "NEXUS-071R5",
            "route": "NEXUS071R5::" + ("+".join(contracts_used) if contracts_used else "EXPLICIT_UNCERTAINTY"),
            "verdict": "SOLVED" if (computed_results and all(c.get("verified") for c in computed_results)) else "UNCERTAIN",
            "verified": bool(computed_results and all(c.get("verified") for c in computed_results)),
            "edges_count": len(cg.edges),
            "edges": edge_dump,
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "answer": ans_text,
        }
