"""NEXUS-073A: Interactive Native Competence Consolidation Chat + Unmodified 6-Probe Benchmark Runner."""
from __future__ import annotations

import argparse
import json
import sys
import time

import torch

import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a


def run_benchmark(device: str) -> int:
    eng = eng73a.NativeCognitiveEngine073A(device=device, allow_online=False)
    passed = 0
    rows = []
    print(f"{'Probe':28s} | {'NEXUS-073A':14s} | Route")
    print("-" * 82)
    for pid, prompt, exp in bench72.PROBES:
        t0 = time.perf_counter()
        res = eng.handle_turn(prompt, allow_web=False)
        dt = round(time.perf_counter() - t0, 3)
        ans = str(res.get("answer", ""))
        ok = bench72._check_hit(ans, exp, pid)
        passed += int(ok)
        tag = f"{'PASS' if ok else 'FAIL'} ({dt}s)"
        print(f"{pid:28s} | {tag:14s} | {res.get('route', '')}")
        rows.append({"probe": pid, "pass": ok, "time_s": dt, "route": res.get("route", ""), "preview": ans.replace("\n", " | ")[:180]})
    print("-" * 82)
    print(f"{'TOTAL':28s} | {passed}/{len(bench72.PROBES)}")
    return 0 if passed >= 5 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-073A Interactive Native Competence Consolidation Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--benchmark", action="store_true", help="Run the unmodified 6-probe regression benchmark")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    if args.benchmark:
        return run_benchmark(args.device)

    print("Loading NEXUS-073A (1-Bit Growth Relational + Typed-State Invariant + 021R1 Composer + Frozen HRL)...")
    eng = eng73a.NativeCognitiveEngine073A(device=args.device, allow_online=not args.offline)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-073A | {res['route']} | sents={res['sentences_parsed']} | "
                f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-073A ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-073A.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-073A.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-073A | {res['route']} | sents={res['sentences_parsed']} | "
            f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
