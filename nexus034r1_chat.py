"""NEXUS-034R1: Ephemeral Multi-Source Internet -> HLR (1-bit 2-Branch) with exact AutoModel DeBERTa loader.

Reuses nexus034_ephemeral_graph and nexus034_chat without modifying prior delivered files.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import torch
from transformers import AutoModel

import nexus028r14_model as r14_model
from nexus032_model import load_grown_checkpoint
import nexus034_chat as base_chat
import nexus034_ephemeral_graph as base_graph

ROOT = Path(__file__).resolve().parent


class EphemeralCognitiveVerifierR1(base_graph.EphemeralCognitiveVerifier):
    def __init__(
        self,
        hlr_ckpt: Path | str = base_graph.DEFAULT_HLR_CKPT,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
    ):
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.hlr, self.hlr_meta = load_grown_checkpoint(hlr_ckpt, self.device)
        self.deberta = AutoModel.from_pretrained(r14_model.DEBERTA_ID).to(self.device).eval()
        self.tokenizer = r14_model.get_tokenizer()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=base_graph.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-034R1-EPHEMERAL-COGNITIVE")
    args = ap.parse_args()

    print("Loading promoted 1-bit 2-branch HLR (10.98 MB) + DeBERTa + spaCy...", flush=True)
    verifier = EphemeralCognitiveVerifierR1(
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
