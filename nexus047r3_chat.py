"""NEXUS-047R3: Fixed Brave 1-req/s Rate-Limiter (no recursion) + Full Enumeration Synthesis.

Reuses NEXUS-047R2 without modifying any prior delivered files, fixing the monkey-patch recursion
in `_rate_limited_brave_search` by capturing `_ORIG_BRAVE_SEARCH` cleanly before wrapping.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import threading
import time
from typing import Any

import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus047_brave_search as brave47
import nexus047_chat as base047
import nexus047r2_chat as base047r2

ROOT = Path(__file__).resolve().parent

# Capture the original Brave function cleanly once at import time (never recurses!)
_ORIG_BRAVE_SEARCH = brave47.query_brave_search
_BRAVE_LOCK = threading.Lock()
_LAST_BRAVE_CALL = 0.0


def rate_limited_brave_search_r3(term: str, count: int = 5) -> list[dict[str, Any]]:
    global _LAST_BRAVE_CALL
    with _BRAVE_LOCK:
        wait = 1.15 - (time.monotonic() - _LAST_BRAVE_CALL)
        if wait > 0:
            time.sleep(wait)
        _LAST_BRAVE_CALL = time.monotonic()
    return _ORIG_BRAVE_SEARCH(term, count=count)


class UnifiedTRIL047R3(base047r2.UnifiedTRIL047R2):
    def __init__(self, *args, **kwargs):
        # Call grandparent init directly to avoid base047r2's recursive monkey-patch!
        base047.UnifiedTRIL047.__init__(self, *args, **kwargs)
        brave47.query_brave_search = rate_limited_brave_search_r3


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047R3-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047R3 (Brave Fixed Rate-Limiter + Full Enumerations + Safe Top-Page Read)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047R3(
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
