"""NEXUS-074E: Interactive Native Semantic Graph Recovery + NEXUS-073A World + NEXUS-021R1 Composer Chat."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import torch

import nexus072_benchmark_compare as bench72
import nexus073a_engine as eng73a
import nexus074_corruption_curriculum as corr74
import nexus074_recovery_model as rec74
import nexus074_train as tr74


def resolve_074_ckpt(run_dir: Path = tr74.DEFAULT_RUN_DIR) -> Path:
    if (run_dir / "selected_074.pt").exists():
        return run_dir / "selected_074.pt"
    for st in reversed(corr74.RECOVERY_STAGES):
        cand = run_dir / f"{st}_unconsolidated.pt"
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"No NEXUS-074 checkpoint found in `{run_dir}`. Run local training first:\n"
        f"  .\\.venv-neural\\Scripts\\python.exe nexus074_train.py --resume-from runs\\NEXUS-073B-IDENTITY\\selected_073b.pt --stages all --device cuda"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-074 Interactive Native Semantic Graph Recovery Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--ckpt", type=Path, default=None)
    ap.add_argument("--recovery-steps", type=int, default=3)
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = args.ckpt or resolve_074_ckpt()
    print(f"Loading NEXUS-074 (`{ckpt.name}` | recovery_steps={args.recovery_steps} | 073A World + 021R1 Composer + Frozen HRL)...")
    eng = eng73a.NativeCognitiveEngine073A(device=args.device, allow_online=not args.offline)
    eng.grounder = rec74.NeuralGraphRecoveryInterface074(
        ckpt_path=ckpt, device=eng.device_str, recovery_steps=args.recovery_steps,
    )

    if args.benchmark:
        passed = 0
        print(f"{'Probe':28s} | {'NEXUS-074':14s} | Route")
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
            f"TRIL-Nexus (NEXUS-074 | {res['route']} | recovery={eng.grounder.last_recovery_trace} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-074 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Topology: {eng.grounder.topology} | Commands: '/recovery', '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-074.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-074.")
            return 0
        if line.lower() == "/recovery":
            print(json.dumps(eng.grounder.last_recovery_trace, indent=2, ensure_ascii=False))
            continue
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-074 | {res['route']} | recovery={eng.grounder.last_recovery_trace} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
