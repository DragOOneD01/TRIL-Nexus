"""NEXUS-071R4R14: Interactive Chat Using R4R13 1-Bit Checkpoint with Sliding-Window Grounding & Universal Modus Tollens."""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus071r4r14_engine as eng14


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R14 Interactive 1-Bit Growth + Sliding Window + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    print("Loading NEXUS-071R4R14 (R4R13 1-Bit Consolidated Checkpoint + Sliding-Window Grounding + 021R1 Composer + Frozen HRL)...")
    eng = eng14.NativeCognitiveEngine071R4R14(device=args.device, allow_online=not args.offline)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R4R14 | {res['route']} | sents={res['sentences_parsed']} | "
                f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R14 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R14.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R14.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R14 | {res['route']} | sents={res['sentences_parsed']} | "
            f"rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
