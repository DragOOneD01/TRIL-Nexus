"""NEXUS-071R4R4: Interactive Chat Loading the Balanced 1-Bit Growth Consolidated Checkpoint."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch

import nexus071r4r3_chat as chat3
import nexus071r4r4_academy_english as ac4

ROOT = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R4 Interactive 1-Bit Growth Relational + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = chat3.resolve_r3_ckpt(ac4.DEFAULT_RUN_DIR)
    print(f"Loading NEXUS-071R4R4 (Native 1-Bit GrowthLinear `{ckpt.name}` + 021R1 Composer + Frozen HRL Frontier)...")
    eng = chat3.NativeGrowthCognitiveEngine071R4R3(device=args.device, allow_online=not args.offline, ckpt_path=ckpt)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-071R4R4"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R4R4 | {res['route']} | rel_edges={res['relational_edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R4 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R4.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R4.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R4 | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
