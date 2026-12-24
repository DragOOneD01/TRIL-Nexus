"""NEXUS-071R1: Interactive & CLI Entry Point (Zero Scripted Problem-Family Templates).

Runs directly on `NativeCognitiveEngine071R1` (`nexus021.Runtime` + `nexus021r1.Composer` + Frozen
`HRL Frontier` `005R6/006/007/008/010/015H` on GTX 1060 CUDA). Every numerical answer comes from a
real safe AST computation and every logical answer comes from an actual deductive step over the
supplied premises — zero scripted problem-family templates, zero edits to frozen versions!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any

import torch

import nexus071r1_engine as eng71r1

ROOT = Path(__file__).resolve().parent


def run_interactive_071r1(engine: eng71r1.NativeCognitiveEngine071R1) -> None:
    print("TRIL-Nexus NEXUS-071R1 Ready (Native HRL + NEXUS-021R1 Composer | Zero Scripted Templates | type 'quit' to exit).")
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


def main() -> None:
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-071R1 (Native HRL + 021R1 Composer, Zero Scripted Templates)")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="Minimal 3-case implementation sanity check.")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-071R1-NATIVE")
    args = ap.parse_args()

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-071R1 (Genuine NEXUS-021R1 Composer + Frozen HRL Frontier | Zero Scripted Templates)...", file=log_stream, flush=True)

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        engine = eng71r1.NativeCognitiveEngine071R1(device=args.device, out_root=args.out_root, allow_online=not args.offline)
    finally:
        sys.stdout = orig_stdout

    if args.smoke:
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        cases = [
            (
                "S1_INVENTORY_LEDGER_CONTRADICTION",
                "A warehouse starts with 120 crates, receives 30 crates, and ships 50 crates. "
                "A clerk counted only 92 crates. How many crates should remain, and is there a discrepancy?",
                lambda r: "100" in r["answer"] and r["contradictions_detected"] >= 1 and "sensor/monitor" not in r["answer"],
            ),
            (
                "S2_MATH_LOGIC_COMPOSED",
                "A tank starts with 100 L, drains at 15 L/min while refilling at 5 L/min. "
                "If volume falls below 60 L, the low-level alarm sounds. After 3 minutes, how many liters remain, and does the alarm sound?",
                lambda r: "70 L" in r["answer"] and "FALSE" in r["answer"] and len(r["contracts_composed"]) >= 2,
            ),
            (
                "S3_DAG_RETENTION",
                "Plan a build pipeline with 3 identical workers. Jobs cannot overlap or be preempted. "
                "Durations: A 4, B 3, C 5, D 2 (requires A and C), E 3 (requires B), F 2 (requires D and E), G 1 (requires F). "
                "Finish by time 10. Starts are nonnegative integers. Return only JSON.",
                lambda r: '"worker"' in r["answer"] and '"G"' in r["answer"],
            ),
        ]
        out = {}
        for name, q, pred in cases:
            res = engine.handle_turn(q, allow_web=False)
            out[name] = {"pass": bool(pred(res)), "route": res["route"], "calls": res["controller_calls"], "sec": res["elapsed_seconds"]}
        engine.rt.finish()
        vram = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
        print(json.dumps({
            "version": "NEXUS-071R1",
            "all_pass": all(v["pass"] for v in out.values()),
            "weights_unchanged": all(engine.rt_report.get("weights_unchanged", {}).values()),
            "vram_peak_mb": vram,
            "cases": out,
        }, indent=2, ensure_ascii=False))
        return

    if args.once is not None:
        res = engine.handle_turn(args.once, allow_web=not args.offline)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(res["answer"])
            print(f"  [{res['route']} | calls={res['controller_calls']} | {res['elapsed_seconds']}s]")
        return

    run_interactive_071r1(engine)


if __name__ == "__main__":
    main()
