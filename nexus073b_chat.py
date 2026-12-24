"""NEXUS-073B: Interactive Chat Running Unmodified NEXUS-073A Engine with the 5-Stage Trained Identity Checkpoint.

Preserves `nexus073a_world.py` and `nexus073a_engine.py` completely unchanged (zero modification to
quantitative world execution!) — simply plugs `runs/NEXUS-073B-IDENTITY/selected_073b.pt` into
`NativeCognitiveEngine073A`!
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import torch

import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a
import nexus073b_identity_trainer as tr73b


def run_benchmark(device: str) -> int:
    eng = eng73a.NativeCognitiveEngine073A(device=device, allow_online=False, ckpt_path=tr73b.DEFAULT_CKPT)
    passed = 0
    print(f"{'Probe':28s} | {'NEXUS-073B':14s} | Route")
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
    print("-" * 82)
    print(f"{'TOTAL':28s} | {passed}/{len(bench72.PROBES)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-073B Interactive Native Semantic Identity + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    if not tr73b.DEFAULT_CKPT.exists():
        raise FileNotFoundError(
            f"NEXUS-073B checkpoint not found at `{tr73b.DEFAULT_CKPT}`. Run local 5-stage training first:\n"
            f"  .\\.venv-neural\\Scripts\\python.exe nexus073b_identity_trainer.py --device cuda"
        )

    if args.benchmark:
        return run_benchmark(args.device)

    print("Loading NEXUS-073B (5-Stage Identity 1-Bit Grounder + Unmodified NEXUS-073A World + 021R1 Composer + Frozen HRL)...")
    eng = eng73a.NativeCognitiveEngine073A(
        device=args.device, allow_online=not args.offline, ckpt_path=tr73b.DEFAULT_CKPT,
    )

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-073B"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-073B | {res['route']} | sents={res['sentences_parsed']} | "
                f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-073B ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Metrics: {eng.grounder.metrics} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-073B.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-073B.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-073B | {res['route']} | sents={res['sentences_parsed']} | "
            f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
