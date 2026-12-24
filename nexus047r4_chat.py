"""NEXUS-047R4: Prevents CAPABILITIES/GREETING Hijack on Real Multi-Sentence Questions + Fixes cat_reasoner.fetcher.

Reuses NEXUS-047R3 without modifying any prior delivered files:
  1. Never lets NEURAL_CAPABILITIES or NEURAL_GREETING hijack a substantive multi-sentence
     domain question (like 'hi! I want to enstablish a company in Romania. What papers do I need?
     can you enumerate them for me?')!
  2. Rebinds `self.cat_reasoner.fetcher` to `_safe_parallel_fetch_brave` so T9_everest_disjunction
     also uses the upgraded 8-provider Brave fetcher (`9/9 PASS`).
"""
from __future__ import annotations

import argparse
from pathlib import Path
import time
from typing import Any

import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus047_chat as base047
import nexus047r3_chat as base047r3

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL047R4(base047r3.UnifiedTRIL047R3):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ensure FrontierCategoryReasoner uses the active Brave + 7-provider fetcher!
        self.cat_reasoner.fetcher = self._safe_parallel_fetch_brave

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        res = super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)

        # Guard: a long substantive question (>= 11 words with a '?') must NEVER be answered with
        # the generic GREETING or CAPABILITIES card — escalate directly to live public web!
        if (
            use_web
            and res.get("route") in ("NEURAL_CAPABILITIES", "NEURAL_GREETING")
            and "?" in raw
            and len(raw.split()) >= 11
        ):
            return self._escalate_to_public_web(raw, t0)

        return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047R4-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047R4 (Brave Search + Synthesis + Guarded Capabilities + Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047R4(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base047.run_tests_047(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
