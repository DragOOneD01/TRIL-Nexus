"""NEXUS-071R4R2: Interactive Chat with Native 1-Bit GrowthLinear Relational Grounder + NEXUS-021R1 Composer + Frozen HRL.

Loads the consolidated 1-bit Growth checkpoint (`runs/NEXUS-071R4R2-GROWTH-ACADEMY/selected.pt`, or
the latest safe `<lesson>_consolidated.pt`) and connects it directly to `nexus021.Runtime` +
`nexus021r1.Composer` + Frozen `HRL Frontier` (`005R6/006/007/008/010/015H`).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch

import nexus071r4_engine as eng71r4
import nexus071r4r2_academy_english as ac2
import nexus071r4r2_growth_grounder as g2

ROOT = Path(__file__).resolve().parent


def resolve_growth_ckpt(run_dir: Path = g2.DEFAULT_RUN_DIR) -> Path:
    promoted = run_dir / "selected.pt"
    if promoted.exists():
        return promoted
    for lesson in reversed(ac2.INTENSIVE_LESSONS):
        cand = run_dir / f"{lesson}_consolidated.pt"
        if cand.exists():
            return cand
    raise FileNotFoundError(
        f"No 1-bit Growth Academy checkpoint found in `{run_dir}`. Run local training first:\n"
        f"  .\\.venv-neural\\Scripts\\python.exe nexus071r4r2_academy_english.py --device cuda"
    )


class NativeGrowthCognitiveEngine071R4R2(eng71r4.NativeCognitiveEngine071R4):
    """Subclasses NativeCognitiveEngine071R4 replacing the grounder with 1-bit NativeGrowthRelationalGrounder."""

    def __init__(self, device: str = "cuda", allow_online: bool = True, ckpt_path: Path | None = None):
        self.device_str = device if (device == "cpu" or torch.cuda.is_available()) else "cpu"
        self.allow_online = allow_online
        self.out_root = ROOT / "runs" / "NEXUS-071R4R2-NATIVE"
        self.out_root.mkdir(parents=True, exist_ok=True)
        run_dir = self.out_root / f"rt_{eng71r4.time.time_ns()}"
        run_dir.mkdir(parents=True, exist_ok=True)

        resolved_ckpt = ckpt_path or resolve_growth_ckpt()
        self.grounder = g2.NeuralGrowthRelationalInterface(ckpt_path=resolved_ckpt, device=self.device_str)

        args = eng71r4.SimpleNamespace(
            device=self.device_str,
            checkpoints=ROOT / "runs",
            formal_memory=None,
            run=run_dir,
            count=8,
            batch=8,
            seed=714201,
            smoke=False,
        )
        self.rt_report = {}
        self.rt = eng71r4.base21.Runtime(args, self.rt_report)
        self.native_rows = eng71r4.base21.cases(self.rt.c, self.rt.r9, 8, 714201)
        self.rt.store(self.native_rows)
        self.composer = eng71r4.comp21.Composer(self.rt)

        self.wm_store = eng71r4.binder55.WorkingMemoryStore()
        self.skill_store = eng71r4.acq65.AcquiredSkillStore()
        self.prev_user_turn = None
        self.last_turn_trace = None


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-071R4R2 Interactive 1-Bit Growth Relational + HRL Frontier Chat")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--once", type=str, default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()

    ckpt = resolve_growth_ckpt()
    print(f"Loading NEXUS-071R4R2 (Native 1-Bit GrowthLinear `{ckpt.name}` + 021R1 Composer + Frozen HRL Frontier)...")
    eng = NativeGrowthCognitiveEngine071R4R2(device=args.device, allow_online=not args.offline, ckpt_path=ckpt)

    if args.once is not None:
        res = eng.handle_turn(args.once)
        res["version"] = "NEXUS-071R4R2"
        if args.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            print(
                f"TRIL-Nexus (NEXUS-071R4R2 | {res['route']} | rel_edges={res['relational_edges_count']} | "
                f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
            )
            print(res["answer"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-071R4R2 ready on {eng.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"1-Bit Topology: {eng.grounder.topology} | Commands: '/graph', 'exit')."
    )
    last_res: dict | None = None
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-071R4R2.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-071R4R2.")
            return 0
        if line.lower() == "/graph" and last_res is not None:
            print(json.dumps(last_res.get("relational_graph", {}), indent=2, ensure_ascii=False))
            continue
        res = eng.handle_turn(line)
        last_res = res
        print(
            f"TRIL-Nexus (NEXUS-071R4R2 | {res['route']} | rel_edges={res['relational_edges_count']} | "
            f"HRL calls={res['controller_calls']} | {res['elapsed_seconds']}s):"
        )
        print(res["answer"])


if __name__ == "__main__":
    sys.exit(main())
