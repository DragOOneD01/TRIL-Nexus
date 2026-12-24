"""NEXUS-046R1: Universal Epistemic Escalation + Temporal Clock + 8-Provider Public Web (fixed import).

Reuses nexus046_chat and nexus046_public_web without modifying prior delivered files.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus044_chat as base044
import nexus046_chat as base046

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL046R1(base046.UnifiedTRIL046):
    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Native Temporal Reality Check
        temp_res = base046.check_temporal_impossibility(raw)
        if temp_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            temp_res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return temp_res

        # 2. Procedural 'if I want to ..., what/how ...?' -> escalate directly to 8-provider safe public web!
        if use_web and re.match(r"^\s*if\s+i\s+want\s+to\b", raw, re.I) and base044.WH_ANYWHERE_RE.search(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            return self._escalate_to_public_web(raw, t0)

        res = base046.base045.UnifiedTRIL045.handle_turn(self, raw, allow_web=use_web, _is_retry=_is_retry)

        # 3. Universal Epistemic Escalation: if online and local route returned UNCERTAIN without searching web -> ESCALATE!
        verdict = res.get("verdict")
        is_uncertain = verdict == "UNCERTAIN" or verdict == ["UNCERTAIN"]
        searched_web = bool(res.get("providers_used")) or any(
            sa.get("providers_used") for sa in res.get("sub_answers", []) if isinstance(sa, dict)
        )
        if use_web and is_uncertain and not searched_web and res.get("route") != "SESSION_IDENTITY_MEMORY":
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-046R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-046R1 (Epistemic Escalation + Temporal Clock + 8-Provider Public Web)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL046R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base046.run_tests_046(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
