"""NEXUS-071R2: Interactive & CLI Entry Point (Semantic Binding & Compositional Grounding).

Runs directly on `NativeCognitiveEngine071R2` (`nexus021.Runtime` + `nexus021r1.Composer` + Frozen
`HRL Frontier` `005R6/006/007/008/010/015H` + Entity-Property-Unit-Time-Condition Semantic Binding).
Zero scripted templates, zero Elvar/Factory hardcoding, zero edits to frozen versions!
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import torch

import nexus071r2_engine as eng71r2

ROOT = Path(__file__).resolve().parent


def run_interactive_071r2(engine: eng71r2.NativeCognitiveEngine071R2) -> None:
    print("TRIL-Nexus NEXUS-071R2 Ready (Semantic Binding + Native HRL + NEXUS-021R1 Composer | type 'quit' to exit).")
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
    ap = argparse.ArgumentParser(description="TRIL-Nexus NEXUS-071R2 (Semantic Binding & Compositional Grounding)")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="Minimal 3-case implementation sanity check.")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-071R2-NATIVE")
    args = ap.parse_args()

    log_stream = sys.stderr if args.json else sys.stdout
    print("Loading TRIL-Nexus NEXUS-071R2 (Semantic Binding + Genuine NEXUS-021R1 Composer + Frozen HRL Frontier)...", file=log_stream, flush=True)

    orig_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr
    try:
        engine = eng71r2.NativeCognitiveEngine071R2(device=args.device, out_root=args.out_root, allow_online=not args.offline)
    finally:
        sys.stdout = orig_stdout

    if args.smoke:
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        cases = [
            (
                "S1_MULTI_ENTITY_BOUND_CONDITIONAL",
                "SiloA starts with 100 kg of grain. SiloB starts with 40 boxes. "
                "Each day SiloA loses 15 kg. If SiloA falls below 80 kg, SiloA receives 20 kg. "
                "After 3 days, how much grain is in SiloA and how many boxes are in SiloB?",
                # Day 1: 100-15=85 (not <80); Day 2: 85-15=70 (<80 -> +20=90); Day 3: 90-15=75 (<80 -> +20=95)! SiloB stays 40!
                lambda r: "95" in r["answer"] and "40" in r["answer"],
            ),
            (
                "S2_OBSERVED_DISCREPANCY_ON_BOUND_SLOT",
                "TankA starts with 80 liters. TankA drains 25 liters. An inspector measured 48 liters in TankA. "
                "How many liters should remain in TankA?",
                lambda r: "55" in r["answer"] and r["contradictions_detected"] >= 1,
            ),
            (
                "S3_INDEPENDENT_LOGIC_WHEN_QUANT_ABSENT",
                "A network has three nodes: Alpha, Beta, and Gamma. Exactly two nodes are faulty. "
                "Whenever Alpha is faulty, Beta triggers an alert. Whenever Beta is faulty, Gamma triggers an alert. "
                "Whenever Gamma is faulty, Alpha triggers an alert. Initially, Alpha and Beta show alerts, while Gamma is silent. "
                "Determine: 1. Which nodes are proven faulty or healthy?",
                lambda r: "Alpha" in r["answer"] and "Gamma" in r["answer"] and "Beta" in r["answer"],
            ),
        ]
        out = {}
        for name, q, pred in cases:
            res = engine.handle_turn(q, allow_web=False)
            out[name] = {"pass": bool(pred(res)), "route": res["route"], "calls": res["controller_calls"], "sec": res["elapsed_seconds"]}
        engine.rt.finish()
        vram = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
        print(json.dumps({
            "version": "NEXUS-071R2",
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

    run_interactive_071r2(engine)


if __name__ == "__main__":
    main()
