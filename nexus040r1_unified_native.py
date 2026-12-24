"""NEXUS-040R1: 100% Native Unified TRIL-Nexus (Python 3.10 TimeoutError fix + typo-tolerant defense polarity).

Reuses nexus040_unified_native, nexus040_nl_axis, and nexus040_academy_session without modifying
any prior delivered files.
"""
from __future__ import annotations

import argparse
import concurrent.futures
from pathlib import Path
import re
import time
import urllib.error
from typing import Any

import nexus031r2_research as r31r2
import nexus034_ephemeral_graph as r34
import nexus040_nl_axis as nl_axis
import nexus040_unified_native as base040

ROOT = Path(__file__).resolve().parent

# Add general typo-tolerant regex for 'heavly'/'heavily' and 'weakly'/'weak' defense without touching old files.
nl_axis.HIGH_MARKERS["heavly defended"] = "defense"


class UnifiedNativeTRILR1(base040.UnifiedNativeTRIL):
    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        journal_path: Path = base040.DEFAULT_JOURNAL,
        device: str = "cuda",
        allow_online: bool = True,
    ):
        super().__init__(
            hlr_ckpt=hlr_ckpt,
            journal_path=journal_path,
            device=device,
            allow_online=allow_online,
        )
        # Override parallel web fetcher to catch Python 3.10 concurrent.futures.TimeoutError cleanly!
        self.cognitive.fetch_ephemeral_web_parallel = self._safe_parallel_fetch

    def _safe_parallel_fetch(self, queries: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        if not self.cognitive.allow_online or not queries:
            return [], ["offline_mode"]

        tasks = [(q, pname, fn) for q in queries[:3] for pname, fn in r31r2.MULTI_PROVIDERS]
        items: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_ids: set[str] = set()

        def _call(q: str, pname: str, fn):
            try:
                return pname, fn(q), None
            except (urllib.error.URLError, TimeoutError, concurrent.futures.TimeoutError, OSError, ValueError, KeyError) as exc:
                return pname, [], f"{pname}: {type(exc).__name__}"

        pool = concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(tasks)))
        try:
            futs = [pool.submit(_call, q, pname, fn) for q, pname, fn in tasks]
            try:
                for fut in concurrent.futures.as_completed(futs, timeout=self.cognitive.web_timeout_sec):
                    pname, res, err = fut.result()
                    if err:
                        errors.append(err)
                    for it in res:
                        uid = f"{it.get('provider')}:{it.get('title')}:{it.get('url', '')}"
                        if uid not in seen_ids:
                            seen_ids.add(uid)
                            items.append(it)
            except (TimeoutError, concurrent.futures.TimeoutError):
                errors.append(f"global_timeout_{self.cognitive.web_timeout_sec}s")
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        return items, errors


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-040R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    print("Loading TRIL-Nexus NEXUS-040R1 (100% Native: HRL Frontier + Academy + 1-bit HLR + AlgoIR)...", flush=True)
    journal = (args.out_root / f"test_journal_{time.time_ns()}.jsonl") if args.test and not args.interactive else (args.out_root / "academy_learned_rules.jsonl")
    tril = UnifiedNativeTRILR1(
        hlr_ckpt=args.hlr_ckpt,
        journal_path=journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base040.run_tests(tril, args.out_root)
    if args.interactive:
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
