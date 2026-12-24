"""NEXUS-071R5R1: Interactive Chat for Identity Conservation + Restored Deductive Logic + HRL Frontier."""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus071r5r1_engine as eng5r1


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R5R1 Interactive Identity-Conservation + Deductive Logic + HRL Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    print("Loading NEXUS-071R5R1 (1-Bit Identity Conservation + Restored Deductive Logic + 021R1 Composer + Frozen HRL)...")
    eng = eng5r1.NativeCognitiveEngine071R5R1(device=args.device, allow_online=not args.offline)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R5R1 | {res['route']} | edges={res['edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R5R1 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.conservation.topology} | Metrics: {eng.conservation.metrics} | Commands: '/trace', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R5R1.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R5R1.")
            return 0
        if line.lower() == "/trace" and last_res is not None:
            print(json.dumps(last_res.get("edges", []), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R5R1 | {res['route']} | edges={res['edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
