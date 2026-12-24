"""NEXUS-074R5: Interactive Native Cognitive Recovery Interface (Section H).

Strictly loads the explicitly requested `--ckpt` (or a genuine NEXUS-074R5 checkpoint from
`runs/NEXUS-074R5-RECOVERY`) and FAILS EXPLICITLY if unavailable — NEVER silently falls
back to an older version (073B, 074R1..R4).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import torch

import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a
import nexus074r5_recovery_model as rec74r5

ROOT = Path(__file__).resolve().parent
RUN_DIR = ROOT / "runs" / "NEXUS-074R5-RECOVERY"


def resolve_074r5_ckpt(explicit_ckpt: Path | None) -> Path:
    if explicit_ckpt is not None:
        if not explicit_ckpt.exists():
            raise FileNotFoundError(f"Explicitly requested checkpoint does NOT exist: `{explicit_ckpt}`")
        return explicit_ckpt

    candidates = [
        RUN_DIR / "selected_074r5_1bit.pt",
        RUN_DIR / "R5_unseen_structure_transfer_best_eval.pt",
        RUN_DIR / "R4_real_grounder_errors_best_eval.pt",
        RUN_DIR / "R3_interacting_compositional_best_eval.pt",
        RUN_DIR / "R2_missing_and_spurious_best_eval.pt",
        RUN_DIR / "R1E_pronominal_identity_best_eval.pt",
        RUN_DIR / "R1D_cross_sentence_identity_best_eval.pt",
        RUN_DIR / "R1C_competing_entities_best_eval.pt",
        RUN_DIR / "R1B_entity_to_property_best_eval.pt",
        RUN_DIR / "R1A_entity_to_value_best_eval.pt",
        RUN_DIR / "R0_preserve_clean_graphs_best_eval.pt",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        f"No NEXUS-074R5 checkpoint found in `{RUN_DIR}`. "
        f"Provide `--ckpt <path>` explicitly or run local NEXUS-074R5 training first (will NOT silently load older versions)."
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R5 Interactive Native Cognitive Recovery")
    ap.add_argument("--ckpt", type=Path, default=None, help="Explicit NEXUS-074R5 checkpoint path (no silent fallback)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = resolve_074r5_ckpt(args.ckpt)
    print(
        f"Loading NEXUS-074R5 (`{ckpt}` | recovery_steps={args.recovery_steps} | "
        f"Restored Frozen 005R7 + 006 + 008 + 012R6 + 073B + 073A World)..."
    )
    eng = eng73a.NativeCognitiveEngine073A(device=args.device, allow_online=not args.offline)
    eng.grounder = rec74r5.NeuralCognitiveRecoveryInterface074R5(
        ckpt_path=ckpt, device=eng.device_str, recovery_steps=args.recovery_steps,
    )

    if args.benchmark:
        passed = 0
        print(f"{'Probe':28s} | {'NEXUS-074R5':14s} | Route")
        print("-" * 82)
        for pid, prompt, exp in bench72.PROBES:
            t0 = time.perf_counter()
            res = eng.handle_turn(prompt, allow_web=False)
            dt = round(time.perf_counter() - t0, 3)
            ok = bench72._check_hit(str(res.get("answer", "")), exp, pid)
            passed += int(ok)
            print(f"{pid:28s} | {('PASS' if ok else 'FAIL') + f' ({dt}s)':14s} | {res.get('route', '')}")
        print("-" * 82)
        print(f"{'TOTAL':28s} | {passed}/{len(bench72.PROBES)}")
        return 0

    if args.once is not None:
        res = eng.handle_turn(args.once)
        tr = eng.grounder.last_recovery_trace
        print(
            f"TRIL-Nexus (NEXUS-074R5 | {res['route']} | steps={tr.get('steps_executed', 0)} "
            f"| revised={tr.get('edges_revised', 0)} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-074R5 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Restored Frozen: {eng.grounder.topology.get('restored_frozen_competencies')} | Commands: '/recovery', '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-074R5.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-074R5.")
            return 0
        if line.lower() == "/recovery":
            print(json.dumps(eng.grounder.last_recovery_trace, indent=2, ensure_ascii=False))
            continue
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        tr = eng.grounder.last_recovery_trace
        print(
            f"TRIL-Nexus (NEXUS-074R5 | {res['route']} | steps={tr.get('steps_executed', 0)} "
            f"| revised={tr.get('edges_revised', 0)} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
