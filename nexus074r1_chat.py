"""NEXUS-074R1: Interactive Native HRL-Controlled Semantic Graph Recovery Interface.

Wires `NeuralGraphRecoveryInterface074R1` (Contextual Encoder -> Typed Semantic Binding ->
HRL Controller -> {Memory, Soft Feedback, Verifier} -> Revised Semantic Representation -> loop)
into the unmodified `NativeCognitiveEngine073A` (073A World + 021R1 Composer + Frozen HRL).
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
import nexus074r1_recovery_model as rec74r1

ROOT = Path(__file__).resolve().parent
RUN_DIR = ROOT / "runs" / "NEXUS-074R1-RECOVERY"


def resolve_074r1_ckpt() -> Path:
    candidates = [
        RUN_DIR / "selected_074r1_1bit.pt",
        RUN_DIR / "R6_unseen_structure_generalization_unconsolidated.pt",
        RUN_DIR / "R5_autonomous_real_errors_unconsolidated.pt",
        RUN_DIR / "R4_interacting_compositional_unconsolidated.pt",
        RUN_DIR / "R3_missing_and_spurious_unconsolidated.pt",
        RUN_DIR / "R2_typed_relation_binding_unconsolidated.pt",
        RUN_DIR / "R1_single_entity_identity_unconsolidated.pt",
        RUN_DIR / "R0_preserve_clean_graphs_unconsolidated.pt",
        ROOT / "runs" / "NEXUS-073B-IDENTITY" / "selected_073b.pt",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(
        f"No NEXUS-074R1 or 073B checkpoint found in `{RUN_DIR}`. Run local training first."
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074R1 Interactive HRL Semantic Graph Recovery")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--ckpt", type=Path, default=None)
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = args.ckpt or resolve_074r1_ckpt()
    print(
        f"Loading NEXUS-074R1 (`{ckpt.name}` | recovery_steps={args.recovery_steps} | "
        f"HRL Controller -> {{Memory, SoftFB, Verifier}} + Typed Binding Loop + 073A World)..."
    )
    eng = eng73a.NativeCognitiveEngine073A(device=args.device, allow_online=not args.offline)
    eng.grounder = rec74r1.NeuralGraphRecoveryInterface074R1(
        ckpt_path=ckpt, device=eng.device_str, recovery_steps=args.recovery_steps,
    )

    if args.benchmark:
        passed = 0
        print(f"{'Probe':28s} | {'NEXUS-074R1':14s} | Route")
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
        print(
            f"TRIL-Nexus (NEXUS-074R1 | {res['route']} | steps={eng.grounder.last_recovery_trace.get('steps_executed', 0)} "
            f"| revised={eng.grounder.last_recovery_trace.get('edges_revised', 0)} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-074R1 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Topology: {eng.grounder.topology} | Commands: '/recovery', '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-074R1.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-074R1.")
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
            f"TRIL-Nexus (NEXUS-074R1 | {res['route']} | steps={tr.get('steps_executed', 0)} "
            f"| revised={tr.get('edges_revised', 0)} | HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
