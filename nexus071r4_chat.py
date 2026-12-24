"""NEXUS-071R4: Interactive Neural Relational Language Acquisition + NEXUS-021R1 Composer Chat.

Usage:
  1) Train locally on GTX 1060 (progressive curriculum to relational F1 convergence):
     .\\.venv-neural\\Scripts\\python.exe nexus071r4_relational_grounder.py --device cuda
  2) Launch interactive chat:
     .\\.venv-neural\\Scripts\\python.exe nexus071r4_chat.py --interactive --device cuda
  3) One-shot query:
     .\\.venv-neural\\Scripts\\python.exe nexus071r4_chat.py --once "<prompt>" --device cuda
"""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus071r4_engine as eng71r4


def run_interactive(device: str, allow_online: bool) -> int:
    print("Loading NEXUS-071R4 (Relational Transformer + Biaffine Binding + 005R6 Soft Feedback + 021R1 Composer + Frozen HRL)...")
    eng = eng71r4.NativeCognitiveEngine071R4(device=device, allow_online=allow_online)
    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Grounder metrics: {eng.grounder.metrics} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus ({res['version']} | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4 Interactive Neural Relational Grounding Engine")
    ap.add_argument("--interactive", action="store_true", help="Launch interactive REPL")
    ap.add_argument("--once", type=str, default=None, help="Run a single prompt and exit")
    ap.add_argument("--json", action="store_true", help="Print full JSON result for --once")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true", help="Disable online open research")
    args = ap.parse_args()

    if args.once is not None:
        eng = eng71r4.NativeCognitiveEngine071R4(device=args.device, allow_online=not args.offline)
        res = eng.handle_turn(args.once)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus ({res['version']} | {res['route']} | rel_edges={res['relational_edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0
    return run_interactive(args.device, allow_online=not args.offline)


if __name__ == "__main__":
    sys.exit(main())
