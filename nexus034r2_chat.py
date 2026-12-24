"""NEXUS-034R2: Validation Suite & Interactive Console (Clean UD + DeBERTa -> Promoted 1-bit HLR)."""
from __future__ import annotations

import argparse
from pathlib import Path

import nexus034_chat as base_chat
import nexus034_ephemeral_graph as base_graph
from nexus034r2_ephemeral_graph import EphemeralCognitiveVerifierR2

ROOT = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=base_graph.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-034R2-EPHEMERAL-COGNITIVE")
    args = ap.parse_args()

    print("Loading promoted 1-bit 2-branch HLR (10.98 MB) + DeBERTa + spaCy...", flush=True)
    verifier = EphemeralCognitiveVerifierR2(
        hlr_ckpt=args.hlr_ckpt,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base_chat.run_tests(verifier, args.out_root)
    if args.interactive:
        base_chat.run_interactive(verifier)


if __name__ == "__main__":
    main()
