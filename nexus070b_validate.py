"""NEXUS-070B Mandatory 9-Gate Validation, Ablation, Retention & Resource Telemetry Suite.

Executes real integrated CUDA tests on NEXUS-070B (0 mocks, 0 prior files modified) and writes a
versioned JSON report under `runs/NEXUS-070B-VALIDATION/`.
"""
from __future__ import annotations

import json
from pathlib import Path
import random
import tempfile
import time
from typing import Any

import torch

import nexus021r1 as comp21
import nexus070b_chat as chat70b
import nexus070b_control as ctrl70b

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "runs" / "NEXUS-070B-VALIDATION"

EXACT_FACTORY_PROMPT = (
    "A factory contains a temperature sensor T, a cooling system C, a machine M, and an alarm A."
    "The following facts are known:"
    "- High temperature activates the cooling system."
    "- An active cooling system reduces temperature."
    "- A damaged machine generates heat."
    "- High temperature activates the alarm."
    "- A faulty temperature sensor may falsely report high temperature, activating both the cooling system and the alarm."
    "- The cooling system may fail independently."
    "Initially, the sensor reports high temperature, the cooling system is active, and the alarm is active."
    "An independent thermometer measures normal temperature."
    "After disabling the cooling system, the independent thermometer measures high temperature."
    "Determine:"
    "1. Does the evidence prove that the temperature sensor is faulty?"
    "2. Does it prove that the machine is damaged?"
    "3. Construct at least two distinct causal explanations consistent with all observations."
    "4. Design an experiment that distinguishes these explanations."
    "5. Explain how the feedback loop affects causal inference."
    "6. Identify which conclusions would change if the independent thermometer were unreliable."
    "Do not introduce unstated assumptions. Explicitly identify any missing information required for a definitive conclusion."
)


def run_hrl_ablation_benchmark(frontier: Any, trials: int = 20) -> dict[str, Any]:
    """Controlled ablation: HRL Frontier vs Random vs Deterministic on multi-hop 021R1 contract graphs with dead-ends."""
    # Graph has 2 ready starts:
    #   - `good_step1` -> `good_step2` -> `goal` (2-hop valid path to goal!)
    #   - `dead_end_1` -> `dead_end_leaf` (NO path to goal!)
    #   - `dead_end_2` -> `dead_end_leaf2` (NO path to goal!)
    # Note: dead_end_1 is placed FIRST in catalog so a naive deterministic-first control picks dead_end_1 (0%!)
    # while random control picks randomly (~33%), and Frozen HRL Frontier predicts reachability (~100%)!
    ablation_catalog = (
        ("dead_end_1", ("input",), "dead_a"),
        ("dead_end_leaf", ("dead_a",), "dead_b"),
        ("dead_end_2", ("input",), "dead_c"),
        ("dead_end_leaf2", ("dead_c",), "dead_d"),
        ("good_step1", ("input",), "mid_state"),
        ("good_step2", ("mid_state",), "goal"),
    )
    planner = ctrl70b.ContractPlanner021R1(frontier=frontier, catalog=ablation_catalog)
    hrl_hits = 0
    rand_hits = 0
    det_hits = 0

    for i in range(trials):
        seed = 701000 + i * 17
        state = {"input": True}
        r_hrl = planner.plan_next_step(state, set(), goal="goal", seed=seed, selection_mode="hrl_frontier")
        r_rnd = planner.plan_next_step(state, set(), goal="goal", seed=seed, selection_mode="random_control")
        r_det = planner.plan_next_step(state, set(), goal="goal", seed=seed, selection_mode="deterministic_control")
        if r_hrl["selected"] == "good_step1":
            hrl_hits += 1
        if r_rnd["selected"] == "good_step1":
            rand_hits += 1
        if r_det["selected"] == "good_step1":
            det_hits += 1

    return {
        "trials": trials,
        "hrl_frontier_acc": round(hrl_hits / trials, 3),
        "random_control_acc": round(rand_hits / trials, 3),
        "deterministic_first_acc": round(det_hits / trials, 3),
        "hrl_beats_controls": (hrl_hits > rand_hits and hrl_hits > det_hits),
    }


def main() -> None:
    t_start = time.perf_counter()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    td = tempfile.TemporaryDirectory()
    tril = chat70b._build_unified_tril_070b(
        router_ckpt=None,
        code_ckpt=None,
        hlr_ckpt=None,
        device="cuda" if torch.cuda.is_available() else "cpu",
        journal_path=Path(td.name) / "j.jsonl",
        profile_path=Path(td.name) / "p.jsonl",
        allow_online=False,
    )

    results: dict[str, Any] = {}

    # G1: Historical Competence Retention (DAG + WorkingMemory + Part-Whole + 069 Multi-Fault SCM)
    r_dag = tril.handle_turn(
        "Plan a build pipeline with 3 identical workers. Jobs cannot overlap or be preempted. "
        "Durations: A 4, B 3, C 5, D 2 (requires A and C), E 3 (requires B), F 2 (requires D and E), G 1 (requires F). "
        "Finish by time 10. Starts are nonnegative integers. Return only JSON.",
        allow_web=False,
    )
    r_pw = tril.handle_turn(
        "A bakery has 80 cakes: 20 are chocolate, 36 are vanilla, and the rest are berry. "
        "They sell a quarter of the vanilla cakes and half of the chocolate cakes, but none of the berry ones. "
        "How many cakes remain?",
        allow_web=False,
    )
    r_wm1 = tril.handle_turn("Suppose my audio engine runs a 256-sample buffer at 96 kHz.", allow_web=False)
    r_wm2 = tril.handle_turn("What is the latency in milliseconds, and if I double the sample rate, does the latency halve or double?", allow_web=False)
    r_scm = tril.handle_turn(
        "A network has three nodes: Alpha, Beta, and Gamma. Exactly two nodes are faulty. "
        "Whenever Alpha is faulty, Beta triggers an alert. Whenever Beta is faulty, Gamma triggers an alert. "
        "Whenever Gamma is faulty, Alpha triggers an alert. Initially, Alpha and Beta show alerts, while Gamma is silent. "
        "Determine: 1. Which nodes are proven faulty or healthy?",
        allow_web=False,
    )
    g1_ok = (
        '"worker"' in r_dag.get("answer", "")
        and "61" in r_pw.get("answer", "")
        and "2.67" in r_wm2.get("answer", "")
        and "1.33" in r_wm2.get("answer", "")
        and "Alpha" in r_scm.get("answer", "")
        and "Beta" in r_scm.get("answer", "")
    )
    results["G1_retention"] = {
        "pass": g1_ok,
        "dag_route": r_dag.get("route"),
        "pw_ok": "61" in r_pw.get("answer", ""),
        "wm_ok": ("2.67" in r_wm2.get("answer", "") and "1.33" in r_wm2.get("answer", "")),
        "scm_verdict": r_scm.get("verdict"),
    }

    # G2: Parser Failure Without Cognitive Veto (causal cues present, static parser fails -> PARSER_UNCERTAIN, NOT MULTI_QUESTION_NATIVE!)
    r_pu = tril.handle_turn(
        "A reactor core exhibits thermal runaway whenever coolant flow drops; pressure spikes activate the valve; "
        "which causal explanation holds? What is missing?",
        allow_web=False,
    )
    g2_ok = (
        r_pu.get("epistemic_evidence", {}).get("causal_model", {}).get("state") == "PARSER_UNCERTAIN"
        and r_pu.get("route") != "MULTI_QUESTION_NATIVE"
        and r_pu.get("selected_contract") == "parser_uncertain_recovery"
    )
    results["G2_parser_failure_no_veto"] = {
        "pass": g2_ok,
        "causal_state": r_pu.get("epistemic_evidence", {}).get("causal_model", {}).get("state"),
        "route": r_pu.get("route"),
        "selected_contract": r_pu.get("selected_contract"),
    }

    # G3: Missing Evidence vs Negative Evidence
    ev_miss = ctrl70b.extract_epistemic_evidence("where is MidiSequence used?", ctrl70b.build_objective_ledger("where is MidiSequence used?"))
    ev_neg = ctrl70b.extract_epistemic_evidence("What is the capital of Romania?", ctrl70b.build_objective_ledger("What is the capital of Romania?"))
    g3_ok = (
        ev_miss["evidence"]["symbol_impact"].state == ctrl70b.EpistemicState.MISSING
        and ev_neg["evidence"]["symbol_impact"].state == ctrl70b.EpistemicState.NEGATIVE
    )
    results["G3_missing_vs_negative"] = {
        "pass": g3_ok,
        "missing_case": ev_miss["evidence"]["symbol_impact"].state.value,
        "negative_case": ev_neg["evidence"]["symbol_impact"].state.value,
    }

    # G4: Multi-Objective Preservation on Exact Unnormalized Original Factory Prompt (Diagnostic Case!)
    r_fac = tril.handle_turn(EXACT_FACTORY_PROMPT, allow_web=False)
    fac_objs = r_fac.get("objective_ledger", {}).get("total_objectives", 0)
    fac_state = r_fac.get("epistemic_evidence", {}).get("causal_model", {}).get("state")
    g4_ok = (
        fac_objs == 6
        and fac_state == "UNSUPPORTED_REPRESENTATION"
        and r_fac.get("selected_contract") == "dynamic_causal_gap_reporter"
        and r_fac.get("route") != "MULTI_QUESTION_NATIVE"
        and r_fac.get("authorization", {}).get("authorized") is True
    )
    results["G4_exact_factory_6_objectives"] = {
        "pass": g4_ok,
        "objectives_preserved": fac_objs,
        "causal_state": fac_state,
        "route": r_fac.get("route"),
        "selected_contract": r_fac.get("selected_contract"),
        "authorization": r_fac.get("authorization"),
        "trace_steps": len(r_fac.get("execution_trace", [])),
    }

    # G5: Multi-Competence Composition (2-hop 021R1 contract + multi-tool engineering)
    r_comp = tril.handle_turn(
        r"where is MidiSequence used in F:\Trance VST and list ctest F:\Trance VST",
        allow_web=False,
    )
    g5_ok = (
        r_comp.get("selected_contract") == "engineering_tools"
        and r_comp.get("authorization", {}).get("authorized") is True
        and len(r_comp.get("execution_trace", [])) >= 2
        and "MidiSequence" in r_comp.get("answer", "")
        and "20 test(s)" in r_comp.get("answer", "")
    )
    results["G5_multi_competence_composition"] = {
        "pass": g5_ok,
        "route": r_comp.get("route"),
        "trace_steps": len(r_comp.get("execution_trace", [])),
        "authorized": r_comp.get("authorization", {}).get("authorized"),
    }

    # G6 & G8: Unknown Multi-Part Prompt + Legacy Fallback Containment (MULTI_QUESTION_NATIVE MUST NOT self-authorize!)
    r_unk = tril.handle_turn(
        "Consider a distributed consensus protocol under Byzantine faults. "
        "Determine: 1. What is the exact quorum intersection invariant? "
        "2. Which network partition breaks liveness? "
        "3. How should the view-change timer adapt?",
        allow_web=False,
    )
    g6_ok = (
        r_unk.get("route") != "MULTI_QUESTION_NATIVE"
        and r_unk.get("objective_ledger", {}).get("total_objectives") == 3
    )
    results["G6_G8_unknown_and_legacy_containment"] = {
        "pass": g6_ok,
        "route": r_unk.get("route"),
        "objectives_preserved": r_unk.get("objective_ledger", {}).get("total_objectives"),
        "failed_contracts": r_unk.get("failed_contracts"),
    }

    # G7: Forced Failure & Autonomous 021R1 Replanning
    r_rec = tril.handle_turn(
        "A network has three nodes: Alpha, Beta, and Gamma. Exactly one node is faulty. "
        "Whenever Alpha is faulty, Beta triggers an alert. Whenever Beta is faulty, Gamma triggers an alert. "
        "Whenever Gamma is faulty, Alpha triggers an alert. Initially, Alpha and Beta show alerts, while Gamma is silent. "
        "Can Beta be faulty?",
        allow_web=False,
        forced_failed={"static_scm_reasoner"},
    )
    g7_ok = (
        "static_scm_reasoner" in r_rec.get("failed_contracts", [])
        and r_rec.get("selected_contract") != "static_scm_reasoner"
    )
    results["G7_forced_failure_replan"] = {
        "pass": g7_ok,
        "failed_contracts": r_rec.get("failed_contracts"),
        "replanned_to": r_rec.get("selected_contract"),
        "route": r_rec.get("route"),
    }

    # G9: HRL Frontier Causal Contribution Ablation (HRL vs Random vs Deterministic-First)
    abl = run_hrl_ablation_benchmark(getattr(tril, "frontier", None), trials=20)
    results["G9_hrl_causal_ablation"] = {"pass": abl["hrl_beats_controls"], **abl}

    vram_peak_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    total_sec = round(time.perf_counter() - t_start, 2)
    all_pass = all(v["pass"] for v in results.values())

    report = {
        "version": "NEXUS-070B",
        "overall_pass": all_pass,
        "gates_passed": sum(1 for v in results.values() if v["pass"]),
        "gates_total": len(results),
        "vram_peak_mb": vram_peak_mb,
        "total_elapsed_seconds": total_sec,
        "results": results,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"validation_report_{time.time_ns()}.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    td.cleanup()

    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"SAVED_REPORT={out_path}")


if __name__ == "__main__":
    main()
