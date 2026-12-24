"""NEXUS-071R3: Interactive Native Contextual Language Grounding + NEXUS-021R1 Composer Chat.

Usage:
  Interactive: .\\.venv-neural\\Scripts\\python.exe nexus071r3_chat.py --interactive --device cuda
  One-shot:    .\\.venv-neural\\Scripts\\python.exe nexus071r3_chat.py --once "<prompt>" --device cuda
  Smoke check: .\\.venv-neural\\Scripts\\python.exe nexus071r3_chat.py --smoke --device cuda
"""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus071r3_engine as eng71r3


def run_smoke(device: str) -> int:
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    eng = eng71r3.NativeCognitiveEngine071R3(device=device, allow_online=False)
    prompts = [
        (
            "generic_periodic_conditional",
            "Cistern Kestrel starts with 120 liters of coolant. Each hour it loses 15 liters. "
            "If coolant drops below 80 liters, the warning lamp activates. "
            "How many liters remain after 3 hours, and does the warning lamp activate?",
        ),
        (
            "generic_modus_tollens",
            "If the valve is sealed, pressure stays constant. Pressure does not stay constant. "
            "What can be concluded about the valve?",
        ),
        (
            "dag_scheduling",
            "Plan a build pipeline with 2 identical workers. Jobs cannot overlap or be preempted. "
            "Durations: A 3, B 2, C 2 (requires A and B). Finish by time 5. Starts are nonnegative integers. Return only JSON.",
        ),
    ]
    rows = []
    for name, pr in prompts:
        res = eng.handle_turn(pr, allow_web=False)
        rows.append({
            "name": name,
            "route": res["route"],
            "verdict": res["verdict"],
            "verified": res["verified"],
            "neural_frames": res["neural_frames_count"],
            "controller_calls": res["controller_calls"],
            "elapsed_s": res["elapsed_seconds"],
            "answer_preview": res["answer"][:260],
        })
    peak_vram_mb = round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(json.dumps({"version": "NEXUS-071R3", "peak_vram_mb": peak_vram_mb, "smoke": rows}, indent=2, ensure_ascii=False))
    return 0


def run_interactive(device: str, allow_online: bool) -> int:
    print("Loading NEXUS-071R3 (Contextual Neural Grounder + 005R6 Soft Feedback + 021R1 Composer + Frozen HRL)...")
    eng = eng71r3.NativeCognitiveEngine071R3(device=device, allow_online=allow_online)
    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(f"NEXUS-071R3 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | Type 'exit' or 'quit' to stop; '/frames' to inspect last neural frames).")
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R3.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R3.")
            return 0
        if line.lower() == "/frames" and last_res is not None:
            print(json.dumps(last_res.get("neural_frames", []), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(f"TRIL-Nexus ({res['version']} | {res['route']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):")
        print(res["answer"])


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R3 Interactive Native Contextual Grounding Engine")
    ap.add_argument("--interactive", action="store_true", help="Launch interactive REPL")
    ap.add_argument("--once", type=str, default=None, help="Run a single prompt and exit")
    ap.add_argument("--smoke", action="store_true", help="Run minimal CUDA sanity check")
    ap.add_argument("--json", action="store_true", help="Print full JSON result for --once")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true", help="Disable online open research")
    args = ap.parse_args()

    if args.smoke:
        return run_smoke(args.device)
    if args.once is not None:
        eng = eng71r3.NativeCognitiveEngine071R3(device=args.device, allow_online=not args.offline)
        res = eng.handle_turn(args.once)
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"TRIL-Nexus ({res['version']} | {res['route']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):")
            print(res["answer"])
        return 0
    return run_interactive(args.device, allow_online=not args.offline)


if __name__ == "__main__":
    sys.exit(main())
