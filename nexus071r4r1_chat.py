"""NEXUS-071R4R1: Interactive Chat Loading the Academy-Promoted Relational Checkpoint.

Automatically loads `runs/NEXUS-071R4R1-ACADEMY/selected.pt` (or the latest safe consolidated
per-lesson checkpoint if partial), and runs `NativeCognitiveEngine071R4` (Multi-Sentence Relational
Transformer + Biaffine Binding + 005R6 Soft Feedback + Genuine 021R1 Composer + Frozen HRL Frontier).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch

import nexus071r4_engine as eng71r4
import nexus071r4r1_academy_trainer as ac71r4r1

ROOT = Path(__file__).resolve().parent


def resolve_academy_ckpt(run_dir: Path = ac71r4r1.DEFAULT_RUN_DIR) -> Path:
    promoted = run_dir / "selected.pt"
    if promoted.exists():
        return promoted
    # Fallback to latest safe consolidated lesson checkpoint (L4 -> L1)
    for lesson in reversed(ac71r4r1.LESSONS):
        cand = run_dir / f"{lesson}_selected.pt"
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"No Academy checkpoint found in `{run_dir}`. Run Academy training first:\n"
        f"  .\\.venv-neural\\Scripts\\python.exe nexus071r4r1_academy_trainer.py --device cuda"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R1 Interactive Academy-Consolidated Relational Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = resolve_academy_ckpt()
    print(f"Loading NEXUS-071R4R1 (Academy checkpoint: `{ckpt.name}`)...")
    eng = eng71r4.NativeCognitiveEngine071R4(
        device=args.device,
        out_root=ROOT / "runs" / "NEXUS-071R4R1-NATIVE",
        allow_online=not args.offline,
        ckpt_path=ckpt,
    )

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-071R4R1"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(f"TRIL-Nexus (NEXUS-071R4R1 | {res['route']} | rel_edges={res['relational_edges_count']} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):")
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R1 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Ckpt: {ckpt.name} | Metrics: {eng.grounder.metrics} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R1.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R1.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R1 | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
