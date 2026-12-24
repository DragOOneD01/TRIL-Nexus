"""NEXUS-071R4R13: Interactive Chat Loading the Full 6-Lesson Joint-Consolidated 1-Bit Checkpoint."""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus071r4r3_chat as chat3
import nexus071r4r5_chat as chat5
import nexus071r4r12_chat as chat12
import nexus071r4r13_academy_english as ac13


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R13 Interactive 6-Lesson Joint-Consolidated 1-Bit + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = chat12.resolve_r12_ckpt(ac13.DEFAULT_RUN_DIR)
    print(f"Loading NEXUS-071R4R13 (6-Lesson 1-Bit `{ckpt.name}` + 021R1 Composer + Frozen HRL Frontier)...")
    eng = chat3.NativeGrowthCognitiveEngine071R4R3(device=args.device, allow_online=not args.offline, ckpt_path=ckpt)
    eng.grounder = chat5.OpenVocabGrowthInterfaceR5(ckpt_path=ckpt, device=eng.device_str)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-071R4R13"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R4R13 | {res['route']} | rel_edges={res['relational_edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R13 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Metrics: {eng.grounder.metrics} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R13.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R13.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R13 | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
