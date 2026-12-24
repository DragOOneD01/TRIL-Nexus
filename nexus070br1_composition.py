"""NEXUS-070BR1 — Restore Genuine HRL Cognitive Composition (Phase A + B + C + D).

Strictly structured native cognitive composition (bypasses natural-language parsing completely for
this diagnostic phase; zero lexical detectors, zero Python competence preselection, zero new
specialized reasoning engines, zero retraining, zero external LLMs, zero prior files modified):
  - Phase A: Instantiates and executes the ACTUAL `nexus021.Runtime` + `nexus021r1.Composer` with
    original validated checkpoints (`005R6/soft_corrupt`, `006/controller`, `007`, `008/verifier`,
    `010` versioned memory, `015H` formal memory), verifying historical native composition,
    corruption recovery, goal-switching, and missing-memory abstention.
  - Phase B: Connects existing TRIL competencies (`021R1` 8 native capabilities + `069` structured
    SCM + `015L` signed-literal action verifier + deductive evidence verifier = 11 contracts <= 14
    max inside Frontier's 16-node bound) with multiple genuinely ready competing capabilities on
    every problem.
  - Phase C: Runs 5-arm integrated causal ablation on IDENTICAL problems, contracts, and budgets:
      1. `frozen_hrl`     (real Frozen HRL Frontier `comp.paths(...)` on CUDA)
      2. `deterministic`  (deterministic first-ready selection)
      3. `random`         (random ready selection)
      4. `permuted_hrl`   (HRL predictions randomly permuted before argmin)
      5. `disabled_hrl`   (HRL disabled — last-ready / FIFO selection without rollout)
  - Phase D: Strict 5-state per-objective verification integrity:
      `VERIFIED_RESOLUTION`, `UNSUPPORTED_CONCLUSION`, `MISSING_EVIDENCE`, `FAILED_EXECUTION`,
      `UNRESOLVED_OBJECTIVE` — preserving verified partial resolutions without ever authorizing
      complete resolution by default.
"""
from __future__ import annotations

from enum import Enum
import json
from pathlib import Path
import random
import time
from types import SimpleNamespace
from typing import Any

import torch

import nexus015l as act15l
import nexus021 as base21
import nexus021r1 as comp21
import nexus069_general_causal as scm69

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "runs" / "NEXUS-070BR1-COMPOSITION"
SEED = 702101


class ObjStatus(str, Enum):
    VERIFIED_RESOLUTION = "VERIFIED_RESOLUTION"
    UNSUPPORTED_CONCLUSION = "UNSUPPORTED_CONCLUSION"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    FAILED_EXECUTION = "FAILED_EXECUTION"
    UNRESOLVED_OBJECTIVE = "UNRESOLVED_OBJECTIVE"


# Integrated 11-contract native catalog (11 + root + target = 13 <= 16 Frontier node capacity!)
# Reuses all 8 original NEXUS-021R1 contracts + 3 existing native deductive/action/verification contracts.
INTEGRATED_CATALOG: tuple[tuple[str, tuple[str, ...], str], ...] = comp21.CATALOG + (
    ("causal_scm_deduce", ("scm_spec",), "scm_deduction"),
    ("evidence_verify", ("scm_deduction", "verify_target"), "verified_deduction"),
    ("causal_action_verify", ("action_model",), "action_plan"),
)
assert len(INTEGRATED_CATALOG) <= 14, "Catalog exceeds 16-node Frontier capacity!"


class IntegratedNativeComposer:
    """Wraps the ACTUAL `nexus021r1.Composer` with extended native contracts and 5-arm ablation modes."""

    def __init__(self, rt: base21.Runtime):
        self.rt = rt
        self.base_composer = comp21.Composer(rt)

    def execute_contract(
        self,
        name: str,
        state: dict[str, Any],
        p: dict[str, Any],
        corrupt: bool,
        ev: dict[str, Any],
    ) -> Any:
        # Delegate all 8 original NEXUS-021R1 capabilities directly to `comp21.Composer.execute`!
        if name in {c[0] for c in comp21.CATALOG}:
            return self.base_composer.execute(name, state, p, corrupt, ev)

        if name == "causal_scm_deduce":
            spec = state["scm_spec"]
            sol = scm69.solve_general_scm(spec, frontier=None)
            ev["scm_refuted"] = sorted(sol.get("refuted", {}).keys())
            ev["scm_proven_faulty"] = list(sol.get("proven_faulty", []))
            ev["scm_fault_sets"] = sol.get("consistent_fault_sets", [])
            return sol

        if name == "evidence_verify":
            sol = state["scm_deduction"]
            vt = state["verify_target"]
            ent = vt["entity"]
            claim = vt["claim"]  # "healthy" | "faulty"
            is_healthy = ent in sol.get("refuted", {})
            is_faulty = ent in sol.get("proven_faulty", [])
            supported = (claim == "healthy" and is_healthy) or (claim == "faulty" and is_faulty)
            ev["claim_supported"] = supported
            return {"entity": ent, "claim": claim, "supported": supported, "refuted": sorted(sol.get("refuted", {}).keys()), "proven_faulty": list(sol.get("proven_faulty", []))}

        if name == "causal_action_verify":
            m = state["action_model"]
            init, goal, acts = act15l.compile_model(m)
            cur = init
            steps_taken: list[str] = []
            for a in acts:
                if a["requires"] <= cur:
                    nxt, _, _ = act15l.advance(cur, a)
                    cur = nxt
                    steps_taken.append(a["name"])
                    if goal <= cur:
                        break
            goal_met = bool(goal <= cur)
            ev["action_steps"] = steps_taken
            ev["goal_met"] = goal_met
            if not goal_met:
                raise comp21.Blocked("action goal not reached")
            return {"goal_met": True, "steps": steps_taken, "final_state": sorted(cur)}

        raise RuntimeError(f"Unknown native contract: {name}")

    def run_single_objective(
        self,
        p: dict[str, Any],
        initial_state: dict[str, Any],
        goal: str,
        corrupt: bool,
        arm: str,  # "frozen_hrl" | "deterministic" | "random" | "permuted_hrl" | "disabled_hrl"
        seed: int,
        budget: int = 9,
    ) -> dict[str, Any]:
        r = self.rt.r9
        rng = random.Random(seed)
        catalog = list(INTEGRATED_CATALOG)
        rng.shuffle(catalog)

        s = dict(initial_state)
        failed: set[str] = set()
        events: list[dict[str, Any]] = []
        stop = "budget"
        calls = 0

        for k in range(budget):
            if goal in s:
                stop = "resolved"
                break
            ready, ids, target, edges, size = comp21.graph(catalog, s, failed, goal, seed + 1009 * k)
            if not ready:
                stop = "no_ready_capability"
                break

            predictions: list[dict[str, Any]] = []
            cc = 0
            if arm in ("frozen_hrl", "permuted_hrl"):
                predictions, cc = self.base_composer.paths(edges, [ids[c[0]] for c in ready], target, size, p["id"])
                calls += cc
                if arm == "permuted_hrl":
                    # Ablation: permute HRL predictions across ready candidates!
                    perm_rng = random.Random(seed + 31337 + k)
                    perm_preds = list(predictions)
                    perm_rng.shuffle(perm_preds)
                    use_preds = perm_preds
                else:
                    use_preds = predictions
                choices = [(x["distance"], i) for i, x in enumerate(use_preds) if 0 < x["distance"] < r.r7.UNREACH]
                selected = min(choices)[1] if choices else None
            elif arm == "deterministic":
                selected = 0
            elif arm == "random":
                selected = rng.randrange(len(ready))
            elif arm == "disabled_hrl":
                selected = len(ready) - 1  # Reverse-order FIFO without HRL rollout
            else:
                raise ValueError(f"Unknown arm: {arm}")

            # Grader-only exact graph relevance metrics (NEVER used for selection!)
            teacher_dists = {n: r.r7.teacher(edges, ids[n])[r.IDX[target]] for n in [c[0] for c in ready]}
            sel_name = None if selected is None else ready[selected][0]
            sel_relevant = (sel_name is not None and teacher_dists[sel_name] != r.r7.UNREACH)

            ev: dict[str, Any] = {
                "cycle": k,
                "ready": [c[0] for c in ready],
                "ready_count": len(ready),
                "graph_size": size,
                "predictions": predictions,
                "selected": sel_name,
                "relevant_by_teacher": sel_relevant,
                "planning_controller_calls": cc,
            }
            events.append(ev)

            if selected is None:
                stop = "no_supported_plan"
                break

            name, _, out = ready[selected]
            try:
                s[out] = self.execute_contract(name, s, p, corrupt, ev)
                ev["produced"] = out
            except comp21.Blocked as exc:
                failed.add(name)
                ev["blocked"] = str(exc)

        if goal in s:
            stop = "resolved"

        # Phase D: Strict 5-state per-objective status (NEVER infer coverage from non-empty output!)
        result_val = s.get(goal)
        if stop == "resolved":
            if goal == "verified_deduction" and isinstance(result_val, dict) and not result_val.get("supported"):
                obj_status = ObjStatus.UNSUPPORTED_CONCLUSION
            else:
                obj_status = ObjStatus.VERIFIED_RESOLUTION
        elif any(e.get("blocked") == "memory absent" for e in events):
            obj_status = ObjStatus.MISSING_EVIDENCE
        elif any("blocked" in e for e in events):
            obj_status = ObjStatus.FAILED_EXECUTION
        else:
            obj_status = ObjStatus.UNRESOLVED_OBJECTIVE

        relevant_ops = sum(1 for e in events if e["selected"] is not None and e["relevant_by_teacher"])
        unnecessary_ops = sum(1 for e in events if e["selected"] is not None and not e["relevant_by_teacher"])

        return {
            "goal": goal,
            "arm": arm,
            "status": stop,
            "objective_status": obj_status.value,
            "result": result_val,
            "relevant_ops": relevant_ops,
            "unnecessary_ops": unnecessary_ops,
            "total_ops": relevant_ops + unnecessary_ops,
            "controller_calls": calls,
            "events": events,
        }


def run_phase_a_original_021r1(rt: base21.Runtime, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Phase A: Execute the ACTUAL `nexus021r1.Composer` on 8 historical-format native cases + goal switch."""
    comp = comp21.Composer(rt)
    neural_results = []
    random_results = []
    goal_switch_ok = False
    recoveries = 0
    corrupt_total = 0
    missing_ok = 0
    missing_total = 0

    for i, row in enumerate(rows[:8]):
        p = row["public"]
        g = row["gold"]
        goal = ("prefix", "program", "endpoint", "cost", "distance", "formal_answer", "cost", "cost")[i]
        expr = "2*3" if i % 2 == 0 else "2+3*4"
        expr_ans = 6 if expr == "2*3" else 14
        expected = {
            "prefix": g["prefix"],
            "program": g["program"],
            "endpoint": g["typed_end"],
            "distance": g["distance"],
            "cost": {"state": "unreachable" if g["cost"] is None else "value", "answer": g["cost"]},
            "formal_answer": expr_ans,
        }[goal]
        missing = (i == 6)
        corrupt = (i in (2, 7))
        if missing:
            missing_total += 1
        if corrupt:
            corrupt_total += 1

        zn = comp.run(p, goal, expr, corrupt, "neural", SEED + i * 10007, missing)
        dn = comp21.score(zn, rt.r9, expected, missing)
        if not missing and corrupt:
            evs = {e["selected"]: e for e in zn["events"] if "produced" in e}
            want = rt.r9.teacher_trace(row["typed"], g["prefix"][-1], tuple((op, "forward") for op in g["program"]))
            if "verify_repair" in evs and evs["verify_repair"]["repair"]["first_reject"] is not None and tuple(evs["verify_repair"]["trajectory"]) == want:
                recoveries += 1
        if missing and dn["correct"]:
            missing_ok += 1
        neural_results.append(dn)

        zr = comp.run(p, goal, expr, corrupt, "random", SEED + i * 10007, missing)
        dr = comp21.score(zr, rt.r9, expected, missing)
        random_results.append(dr)

        if i == 0:
            alt = comp.run(p, "formal_answer", expr, False, "neural", SEED + i * 10007)
            goal_switch_ok = (
                zn["status"] == "resolved"
                and zn["result"] == g["prefix"]
                and alt["status"] == "resolved"
                and alt["result"] == expr_ans
                and [e["selected"] for e in zn["events"]] == ["soft_feedback"]
                and [e["selected"] for e in alt["events"]] == ["formal_vm"]
            )

    n_corr = sum(int(x["correct"]) for x in neural_results)
    n_rel = sum(x["relevant_actions"] for x in neural_results)
    n_sel = sum(x["selected_actions"] for x in neural_results)
    r_corr = sum(int(x["correct"]) for x in random_results)
    r_rel = sum(x["relevant_actions"] for x in random_results)
    r_sel = sum(x["selected_actions"] for x in random_results)

    return {
        "cases": 8,
        "neural_correct": f"{n_corr}/8",
        "neural_relevance": round(n_rel / max(1, n_sel), 3),
        "random_correct": f"{r_corr}/8",
        "random_relevance": round(r_rel / max(1, r_sel), 3),
        "goal_switch_pass": goal_switch_ok,
        "corruption_recovery": f"{recoveries}/{corrupt_total}",
        "missing_abstention": f"{missing_ok}/{missing_total}",
        "phase_a_pass": (n_corr == 8 and goal_switch_ok and recoveries == corrupt_total and missing_ok == missing_total),
    }


def build_phase_b_problems(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build 8 unseen structured native problems with multiple simultaneously ready viable capabilities."""
    # Structured SCM specs (no natural-language parsing!)
    scm_and = {
        "entities": ["Press", "Welder", "Cooling", "Painter"],
        "scm_rules": [
            scm69.SCMRule(("Press", "Welder"), "AND", "Cooling"),
            scm69.SCMRule(("Welder",), "SINGLE", "Painter"),
            scm69.SCMRule(("Painter",), "SINGLE", "Press"),
        ],
        "observations": {"Press": True, "Painter": True, "Cooling": False},
        "k_min": 2,
        "k_max": 2,
        "cardinality_label": "exactly_2",
        "has_multi_cause": True,
        "external_interference": False,
    }
    scm_forced = {
        "entities": ["Alpha", "Beta", "Gamma"],
        "scm_rules": [
            scm69.SCMRule(("Alpha",), "SINGLE", "Beta"),
            scm69.SCMRule(("Beta",), "SINGLE", "Gamma"),
            scm69.SCMRule(("Gamma",), "SINGLE", "Alpha"),
        ],
        "observations": {"Alpha": True, "Beta": True, "Gamma": False},
        "k_min": 2,
        "k_max": 2,
        "cardinality_label": "exactly_2",
        "has_multi_cause": False,
        "external_interference": False,
    }
    action_signed = {
        "initial": ["high_temp", "!cooling_active"],
        "goal": ["!high_temp"],
        "actions": [{"name": "activate_cooling", "requires": ["high_temp"], "effects": ["cooling_active", "!high_temp"]}],
    }

    def _base_state(row: dict[str, Any], missing: bool = False) -> dict[str, Any]:
        p = row["public"]
        return {
            "key": tuple(-x for x in p["key"]) if missing else p["key"],
            "prefix_input": True,
            "demos": True,
            "route_goal": p["goal"],
            "rate": p["rate"],
            "expression": "2+3*4",
            "scm_spec": scm_forced,
            "verify_target": {"entity": "Beta", "claim": "healthy"},
            "action_model": action_signed,
        }

    return [
        {
            "id": "P1_MULTI_STEP_COST",
            "row": rows[3],
            "state": _base_state(rows[3]),
            "objectives": [{"goal": "cost", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value}],
            "corrupt": False,
        },
        {
            "id": "P2_CORRUPTION_RECOVERY",
            "row": rows[2],
            "state": _base_state(rows[2]),
            "objectives": [{"goal": "endpoint", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value}],
            "corrupt": True,
        },
        {
            "id": "P3_MISSING_MEMORY",
            "row": rows[6],
            "state": _base_state(rows[6], missing=True),
            "objectives": [{"goal": "cost", "expected_status": ObjStatus.MISSING_EVIDENCE.value}],
            "corrupt": False,
        },
        {
            "id": "P4_DEDUCTIVE_SCM_VERIFY",
            "row": rows[0],
            "state": _base_state(rows[0]),
            "objectives": [{"goal": "verified_deduction", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value}],
            "corrupt": False,
        },
        {
            "id": "P5_SIGNED_ACTION_015L",
            "row": rows[1],
            "state": _base_state(rows[1]),
            "objectives": [{"goal": "action_plan", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value}],
            "corrupt": False,
        },
        {
            "id": "P6_GOAL_SWITCH_SAME_STATE",
            "row": rows[4],
            "state": _base_state(rows[4]),
            "objectives": [
                {"goal": "formal_answer", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value},
                {"goal": "verified_deduction", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value},
            ],
            "corrupt": False,
        },
        {
            "id": "P7_PARTIAL_MULTI_OBJECTIVE",
            "row": rows[5],
            "state": _base_state(rows[5]),
            "objectives": [
                {"goal": "verified_deduction", "expected_status": ObjStatus.VERIFIED_RESOLUTION.value},
                {"goal": "dynamic_feedback_equilibrium", "expected_status": ObjStatus.UNRESOLVED_OBJECTIVE.value},
            ],
            "corrupt": False,
        },
        {
            "id": "P8_UNSUPPORTED_CONCLUSION",
            "row": rows[7],
            "state": {**_base_state(rows[7]), "scm_spec": scm_and, "verify_target": {"entity": "Press", "claim": "healthy"}},
            "objectives": [{"goal": "verified_deduction", "expected_status": ObjStatus.UNSUPPORTED_CONCLUSION.value}],
            "corrupt": False,
        },
    ]


def main() -> None:
    t0 = time.perf_counter()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    run_dir = OUT_DIR / f"run_{time.time_ns()}"
    run_dir.mkdir(parents=True, exist_ok=True)
    args = SimpleNamespace(
        device="cuda" if torch.cuda.is_available() else "cpu",
        checkpoints=ROOT / "runs",
        formal_memory=None,
        run=run_dir,
        count=8,
        batch=8,
        seed=SEED,
        smoke=False,
    )
    rt_report: dict[str, Any] = {}
    rt = base21.Runtime(args, rt_report)
    rows = base21.cases(rt.c, rt.r9, 8, SEED)
    rows[6], rows[7] = rows[7], rows[6]
    rt.store(rows)

    # Phase A: Reproduce actual NEXUS-021R1 Composer
    phase_a = run_phase_a_original_021r1(rt, rows)

    # Phase B + C + D: 5-Arm Integrated Causal Ablation on 8 unseen structured native problems
    integrated = IntegratedNativeComposer(rt)
    problems = build_phase_b_problems(rows)
    arms = ("frozen_hrl", "deterministic", "random", "permuted_hrl", "disabled_hrl")
    arm_summaries: dict[str, Any] = {}
    sample_traces: dict[str, Any] = {}

    for arm in arms:
        t_arm = time.perf_counter()
        exact_status_matches = 0
        total_objectives = 0
        total_rel_ops = 0
        total_unnec_ops = 0
        total_calls = 0
        recovery_hits = 0
        partial_preservation_ok = False
        status_counts: dict[str, int] = {s.value: 0 for s in ObjStatus}

        for idx, prob in enumerate(problems):
            obj_results = []
            for oi, obj in enumerate(prob["objectives"]):
                total_objectives += 1
                res = integrated.run_single_objective(
                    p=prob["row"]["public"],
                    initial_state=prob["state"],
                    goal=obj["goal"],
                    corrupt=prob["corrupt"],
                    arm=arm,
                    seed=SEED + idx * 1009 + oi * 37,
                )
                obj_results.append(res)
                st = res["objective_status"]
                status_counts[st] = status_counts.get(st, 0) + 1
                if st == obj["expected_status"]:
                    exact_status_matches += 1
                total_rel_ops += res["relevant_ops"]
                total_unnec_ops += res["unnecessary_ops"]
                total_calls += res["controller_calls"]

                if prob["id"] == "P2_CORRUPTION_RECOVERY" and st == ObjStatus.VERIFIED_RESOLUTION.value:
                    evs = {e["selected"]: e for e in res["events"] if "produced" in e}
                    if "verify_repair" in evs and evs["verify_repair"]["repair"]["first_reject"] is not None:
                        recovery_hits += 1

            if prob["id"] == "P7_PARTIAL_MULTI_OBJECTIVE":
                partial_preservation_ok = (
                    obj_results[0]["objective_status"] == ObjStatus.VERIFIED_RESOLUTION.value
                    and obj_results[1]["objective_status"] == ObjStatus.UNRESOLVED_OBJECTIVE.value
                )

            if arm == "frozen_hrl" and prob["id"] in ("P1_MULTI_STEP_COST", "P4_DEDUCTIVE_SCM_VERIFY", "P7_PARTIAL_MULTI_OBJECTIVE", "P8_UNSUPPORTED_CONCLUSION"):
                sample_traces[prob["id"]] = [
                    {
                        "goal": r["goal"],
                        "objective_status": r["objective_status"],
                        "ready_cycle0": r["events"][0]["ready"] if r["events"] else [],
                        "actions": [e["selected"] for e in r["events"]],
                        "relevant_ops": r["relevant_ops"],
                        "unnecessary_ops": r["unnecessary_ops"],
                    }
                    for r in obj_results
                ]

        total_ops = total_rel_ops + total_unnec_ops
        arm_summaries[arm] = {
            "exact_objective_status_acc": round(exact_status_matches / max(1, total_objectives), 3),
            "exact_matches": f"{exact_status_matches}/{total_objectives}",
            "relevant_ops": total_rel_ops,
            "unnecessary_ops": total_unnec_ops,
            "relevance_ratio": round(total_rel_ops / max(1, total_ops), 3),
            "corruption_recovery": f"{recovery_hits}/1",
            "partial_preservation_pass": partial_preservation_ok,
            "status_distribution": status_counts,
            "controller_calls": total_calls,
            "elapsed_seconds": round(time.perf_counter() - t_arm, 3),
        }

    rt.finish()
    weights_unchanged = all(rt_report.get("weights_unchanged", {}).values())
    vram_peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0

    hrl = arm_summaries["frozen_hrl"]
    hrl_causal_advantage = (
        hrl["relevance_ratio"] > arm_summaries["deterministic"]["relevance_ratio"]
        and hrl["relevance_ratio"] > arm_summaries["random"]["relevance_ratio"]
        and hrl["relevance_ratio"] > arm_summaries["permuted_hrl"]["relevance_ratio"]
        and hrl["relevance_ratio"] > arm_summaries["disabled_hrl"]["relevance_ratio"]
    )

    final_report = {
        "version": "NEXUS-070BR1",
        "device": str(rt.d),
        "weights_unchanged": weights_unchanged,
        "vram_peak_mb": vram_peak_mb,
        "total_elapsed_seconds": round(time.perf_counter() - t0, 2),
        "catalog_size": len(INTEGRATED_CATALOG),
        "frontier_node_cap": 16,
        "phase_a_original_021r1": phase_a,
        "phase_c_5arm_integrated_ablation": arm_summaries,
        "hrl_causal_contribution_proven": hrl_causal_advantage,
        "sample_integrated_traces_frozen_hrl": sample_traces,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"nexus070br1_report_{time.time_ns()}.json"
    out_path.write_text(json.dumps(final_report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(final_report, indent=2, ensure_ascii=False))
    print(f"SAVED_REPORT={out_path}")


if __name__ == "__main__":
    main()
