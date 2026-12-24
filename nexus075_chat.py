"""NEXUS-075: Interactive Console Built Around 015IR3 + 021R1 + 019R1.

Commands:
  - `skills`, `7+5`, `gcd(84,30)` -> 015IR3 formal VM via 021R1 Composer
  - `/cartography`                -> 019R1 live compositional geometry probe on frozen 005R6
  - `/trace`                      -> inspect full 021R1 HRL Frontier plan, actions & controller calls
  - `/evidence <scope> <source>`  -> inspect exact 015IR3 EvidenceMemory record & quarantine state
  - Natural-language analytical problems -> routed through 021R1 HRL Frontier contracts with zero parser veto
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import torch

import nexus075_core_trunk as trunk75


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXUS-075 Interactive Main Trunk (015IR3 + 021R1 + 019R1)")
    ap.add_argument("--device", type=str, default="cuda", choices=("cuda", "cpu"))
    ap.add_argument("--advisory-ckpt", type=Path, default=None, help="Optional advisory grounder checkpoint (073B/074R5)")
    ap.add_argument("--once", type=str, default=None)
    args = ap.parse_args()

    print("Loading NEXUS-075 Main Trunk (Core: 015IR3 EvidenceMemory + Ext1: 021R1 HRL Composer + Ext2: 019R1 Cartography)...")
    trunk = trunk75.Nexus075CoreTrunk(device=args.device, advisory_ckpt=args.advisory_ckpt)

    if args.once is not None:
        tr = trunk.handle_prompt(args.once)
        print(
            f"TRIL-Nexus (NEXUS-075 | goal={tr['resolved_goal']} | status={tr['status']} "
            f"| actions={[e['selected'] for e in tr['events']]} | HRL calls={tr['controller_calls']} | {tr['elapsed_seconds']}s):"
        )
        print(json.dumps(tr["result"], indent=2, ensure_ascii=False) if isinstance(tr["result"], (dict, list)) else tr["result"])
        return 0

    vram_mb = round(torch.cuda.memory_allocated() / (1024 * 1024), 1) if torch.cuda.is_available() else 0.0
    print(
        f"NEXUS-075 ready on {trunk.device_str.upper()} (VRAM: {vram_mb} MB | "
        f"Contracts: {len(trunk75.TRUNK_CATALOG_075)} | Commands: 'skills', '/cartography', '/trace', '/evidence <scope> <src>', 'exit')."
    )
    while True:
        try:
            line = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting NEXUS-075.")
            return 0
        if not line:
            continue
        if line.lower() in ("exit", "quit", "/exit", "/quit"):
            print("Exiting NEXUS-075.")
            return 0
        if line.lower() == "/trace":
            print(json.dumps(trunk.last_trace, indent=2, ensure_ascii=False))
            continue
        if line.lower().startswith("/evidence "):
            parts = line.split(maxsplit=2)
            if len(parts) == 3:
                ev, val, conf = trunk.lookup_evidence(parts[1], parts[2])
                print(json.dumps({"scope": parts[1], "source": parts[2], "events": ev, "value": val, "quarantined_conflict": conf}, indent=2))
            else:
                print("Usage: /evidence <scope> <source>")
            continue
        tr = trunk.handle_prompt(line)
        print(
            f"TRIL-Nexus (NEXUS-075 | goal={tr['resolved_goal']} | status={tr['status']} "
            f"| actions={[e['selected'] for e in tr['events']]} | HRL calls={tr['controller_calls']} | {tr['elapsed_seconds']}s):"
        )
        print(json.dumps(tr["result"], indent=2, ensure_ascii=False) if isinstance(tr["result"], (dict, list)) else tr["result"])


if __name__ == "__main__":
    sys.exit(main())
