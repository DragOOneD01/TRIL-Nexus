"""NEXUS-071: Native Cognitive Integration — Interactive & CLI Entry Point.

Runs directly on `NativeCognitiveEngine071` (`nexus021.Runtime` + `nexus021r1.Composer` + Frozen
`HRL Frontier` on GTX 1060 CUDA) — NOT a wrapper around rejected NEXUS-070B or legacy NEXUS-040!
Preserves all frozen historical artifacts (0 prior files modified, zero external LLMs, zero web
search on self-contained analytical problems, TRIL Alien-Space preserved for open research).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import torch

import nexus071_native_engine as eng71

ROOT = Path(__file__).resolve().parent


def run_interactive_071(engine: eng71.NativeCognitiveEngine071) -> None:
    print("TRIL-Nexus NEXUS-071 Ready (Native HRL + NEXUS-021R1 Composer | type 'quit' to exit).")
    while True:
        try:
            user_in = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nTRIL-Nexus: Goodbye!")
            break
        if not user_in:
            continue
        if user_in.lower() in ("quit", "exit", "bye"):
            print("TRIL-Nexus: Goodbye!")
            break
        res = engine.handle_turn(user_in)
        print(f"TRIL-Nexus: {res['answer']}")
        print(f"  [{res['route']} | calls={res['controller_calls']} | {res['elapsed_seconds']}s]")


def run_implementation_checks(engine: eng71.NativeCognitiveEngine071) -> dict[str, Any]:
    """Implementation-level functionality and historical retention checks (not external acceptance suite)."""
    t0 = time.perf_counter()
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()

    checks: list[tuple[str, str, Any]] = [
        (
            "C1_COMPOSED_MATH_LOGIC_CONTRADICTION",
            "A tank starts with 100 L, drains at 15 L/min while refilling at 5 L/min. "
            "If volume falls below 60 L, the low-level alarm sounds. "
            "After 3 minutes, how many liters remain, and does the alarm sound? "
            "If the alarm actually sounded at 3 minutes, what assumption must be revised?",
            lambda r: "70 L" in r["answer"] and "FALSE" in r["answer"] and r["contradictions_detected"] >= 1 and len(r["contracts_composed"]) >= 2,
        ),
        (
            "C2_PART_WHOLE_RETENTION",
            "A bakery has 80 cakes: 20 are chocolate, 36 are vanilla, and the rest are berry. "
            "They sell a quarter of the vanilla cakes and half of the chocolate cakes, but none of the berry ones. "
            "How many cakes remain?",
            lambda r: "61" in r["answer"],
        ),
        (
            "C3_MULTI_FAULT_SCM_RETENTION",
            "A network has three nodes: Alpha, Beta, and Gamma. Exactly two nodes are faulty. "
            "Whenever Alpha is faulty, Beta triggers an alert. Whenever Beta is faulty, Gamma triggers an alert. "
            "Whenever Gamma is faulty, Alpha triggers an alert. Initially, Alpha and Beta show alerts, while Gamma is silent. "
            "Determine: 1. Which nodes are proven faulty or healthy?",
            lambda r: "Alpha" in r["answer"] and "Gamma" in r["answer"] and "Beta" in r["answer"],
        ),
        (
            "C4_DAG_3_WORKERS_RETENTION",
            "Plan a build pipeline with 3 identical workers. Jobs cannot overlap or be preempted. "
            "Durations: A 4, B 3, C 5, D 2 (requires A and C), E 3 (requires B), F 2 (requires D and E), G 1 (requires F). "
            "Finish by time 10. Starts are nonnegative integers. Return only JSON.",
            lambda r: '"worker"' in r["answer"] and '"G"' in r["answer"],
        ),
        (
            "C5_SIGNED_FEEDBACK_DYNAMIC",
            "A reactor has a coolant valve and thermal sensor. High temperature activates the coolant valve. "
            "An active coolant valve reduces temperature. Initially the sensor reports high while an independent gauge measures normal. "
            "After disabling the coolant valve, the independent gauge measures high. "
            "Explain how the feedback loop affects diagnosis and what changes if the independent gauge is unreliable.",
            lambda r: "signed_feedback_analyzer" in r["contracts_composed"] and "015L" in r["answer"],
        ),
        (
            "C6_PARTIAL_MT_AQUATIC",
            "An aquatic ecosystem contains algae blooms, dissolved oxygen, and a bio-filter. "
            "Dense algae deplete dissolved oxygen. Active bio-filtration clears algae. "
            "If the aeration pump stops, dissolved oxygen drops immediately. "
            "Initially the bio-filter is running and a handheld probe shows adequate oxygen. "
            "After shutting down the bio-filter, the probe shows low oxygen. "
            "Determine whether the aeration pump could have stopped initially.",
            lambda r: "NOT (the aeration pump stops)" in r["answer"] and len(r["contracts_composed"]) >= 2,
        ),
        (
            "C7_WORKING_MEMORY_LATENCY",
            "Suppose my audio engine runs a 256-sample buffer at 96 kHz. "
            "What is the latency in milliseconds, and if I double the sample rate, does the latency halve or double?",
            lambda r: "2.67" in r["answer"] and "1.33" in r["answer"],
        ),
    ]

    results: dict[str, Any] = {}
    for name, q, pred in checks:
        r = engine.handle_turn(q, allow_web=False)
        ok = bool(pred(r))
        results[name] = {
            "pass": ok,
            "route": r["route"],
            "contracts_composed": r["contracts_composed"],
            "controller_calls": r["controller_calls"],
            "elapsed_seconds": r["elapsed_seconds"],
        }

    engine.rt.finish()
    weights_ok = all(engine.rt_report.get("weights_unchanged", {}).values())
    vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    passed = sum(1 for v in results.values() if v["pass"])
    return {
        "version": "NEXUS-071",
        "device": str(engine.rt.d),
        "weights_unchanged": weights_ok,
        "vram_peak_mb": vram_mb,
        "checks_passed": f"{passed}/{len(results)}",
        "all_pass": (passed == len(results) and weights_ok),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "results": results,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-071 (Native Cognitive Integration via NEXUS-021R1 Composer + Frozen HRL)")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-check", action="store_true", help="Run implementation-level functionality & retention checks.")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-071-NATIVE")
    args = ap.parse_args()

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-071 (Genuine NEXUS-021R1 Composer + Frozen HRL Frontier 005R6/006/007/008/010/015H)...", file=log_stream, flush=True)

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        engine = eng71.NativeCognitiveEngine071(device=args.device, out_root=args.out_root, allow_online=not args.offline)
    finally:
        sys.stdout = orig_stdout

    if args.self_check:
        rep = run_implementation_checks(engine)
        out_p = args.out_root / f"self_check_{time.time_ns()}.json"
        out_p.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        print(f"SAVED_CHECK={out_p}")
        return

    if args.once is not None:
        res = engine.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(res["answer"])
            print(f"  [{res['route']} | calls={res['controller_calls']} | {res['elapsed_seconds']}s]")
        return

    run_interactive_071(engine)


if __name__ == "__main__":
    main()
