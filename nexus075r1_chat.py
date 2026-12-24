"""NEXUS-075R1: Interactive Native Cognitive Console (015IR3 + 021R1 + 019R1).

Commands:
  - Any natural-language or mathematical prompt -> Objective Ledger + 021R1 HRL Composer + Cognitive Verifier
  - `/scope <name>`  -> switch conversational & 015IR3 EvidenceMemory scope (strict isolation)
  - `/trace`         -> inspect full per-objective 021R1 HRL Frontier & verifier trace
  - `/cartography`   -> live 019R1 compositional geometry probe on frozen 005R6
  - `/memory`        -> inspect active scope turns, last math result & unresolved objectives
"""
from __future__ import annotations

import argparse
import json
import sys

import torch

import nexus075r1_core as core75r1


def _print_report(rep: dict) -> None:
    print(
        f"TRIL-Nexus (NEXUS-075R1 | scope={rep['scope']} | {rep['overall_status']} "
        f"| {rep['resolved_count']}/{rep['total_objectives']} resolved | HRL calls={rep['controller_calls']} | {rep['elapsed_seconds']}s):"
    )
    for o in rep["objectives"]:
        st = o["status"]
        if st == "VERIFIED_RESOLVED":
            ans = o["answer"]
            if isinstance(ans, dict) and "json_compact" in ans:
                txt = ans["json_compact"]
            elif isinstance(ans, dict) and "conclusion" in ans:
                txt = ans["conclusion"]
            elif isinstance(ans, dict) and "answer" in ans:
                txt = f"{ans['answer']} (via {ans.get('engine', '015IR3_FORMAL_VM')})"
            elif isinstance(ans, dict) and "steps" in ans:
                txt = "\n    ".join(str(x) for x in ans["steps"])
            elif isinstance(ans, (dict, list)):
                txt = json.dumps(ans, ensure_ascii=False)
            else:
                txt = str(ans)
            print(f"  [{o['id']} | {st} | {o.get('resolved_goal', '')}]: {txt}")
        else:
            print(f"  [{o['id']} | {st}]: {o.get('reason', 'Unresolved')} (objective: {o['objective']})")


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-075R1 Interactive Native Cognitive Console")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--scope", type=str, default="default")
    ap.add_argument("--once", type=str, default=None)
    args = ap.parse_args()

    print("Loading NEXUS-075R1 (015IR3 Core + 021R1 Frozen HRL Composer + 019R1 Cartography + Cognitive Verifier)...")
    core = core75r1.Nexus075R1Core(device=args.device)
    core.set_scope(args.scope)

    if args.once is not None:
        _print_report(core.handle_turn(args.once))
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-075R1 ready on {core.device_str.upper()} (VRAM: {vram_mb} MB | scope={core.active_scope} | "
        f"Commands: '/scope <name>', '/trace', '/memory', '/cartography', 'exit')."
    )
    while True:
        try:
            line = input(f"\nYou [{core.active_scope}]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-075R1.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-075R1.")
            return 0
        if line.lower().startswith("/scope "):
            core.set_scope(line.split(maxsplit=1)[1])
            print(f"Switched active scope to `{core.active_scope}` (strictly isolated).")
            continue
        if line.lower() == "/trace":
            print(json.dumps(core.last_turn_report, indent=2, ensure_ascii=False))
            continue
        if line.lower() == "/memory":
            sc = core.get_scope_state()
            print(json.dumps({
                "scope": sc.scope,
                "turns": len(sc.turns),
                "last_math_answer": sc.last_math_answer,
                "unresolved_objectives": sc.unresolved_objectives,
            }, indent=2, ensure_ascii=False))
            continue
        _print_report(core.handle_turn(line))


if __name__ == "__main__":
    sys.exit(main())
