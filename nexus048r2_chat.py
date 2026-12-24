"""NEXUS-048R2: Eliminates Legacy Wikipedia Fallback (EXTRACTIVE_QA_WEB_SUMMARY -> Brave + RAM Page Reader).

Reuses NEXUS-048R1 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded answers,
zero internet bytes persisted to disk):
  1. Intercepts legacy `EXTRACTIVE_QA_WEB_SUMMARY` (the pre-Brave Wikipedia-only fallback that produced
     random Wikipedia articles like 'SXSW 2025' on 'I designed a VST3. whitch online shops alow me to
     monetize it?') and failed `EXTRACTIVE_QA_WEB` turns, upgrading them directly to NEXUS-048R1's
     Brave Search + Top-3 Safe RAM Page Reader + Local GPU Neural Cross-Encoder Ranker!
  2. Adds general typo tolerance (`whitch -> which`, `alow -> allow`, `wich -> which`, `alot -> a lot`)
     and trims mid-passage blog boilerplate (`Tagged with ...`) for crisp, actionable bullets.
  3. Adds `T11_vst3_monetize_general` to the automated validation suite (11/11 tests) without any
     domain-specific hardcoding.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus048_chat as base048
import nexus048r1_chat as base048r1

ROOT = Path(__file__).resolve().parent

EXTRA_TYPOS = (
    (r"\bwhitch\b", "which"),
    (r"\bwich\b", "which"),
    (r"\balow\b", "allow"),
    (r"\balows\b", "allows"),
    (r"\balot\b", "a lot"),
    (r"\bshoul\b", "should"),
    (r"\bwere\s+can\s+i\b", "where can I"),
)
INLINE_BOILERPLATE_TAIL_RE = re.compile(
    r"\s*(?:Tagged\s+with\b.*|Do\s+you\s+ever\s+write\b.*|Read\s+more\b.*)$",
    re.I,
)


def normalize_user_typos_general(raw: str) -> str:
    s = raw
    for pat, rep in EXTRA_TYPOS:
        s = re.sub(pat, rep, s, flags=re.I)
    return s


class UnifiedTRIL048R2(base048r1.UnifiedTRIL048R1):
    def _rank_passages_neural(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        max_bullets: int = 5,
    ) -> tuple[list[tuple[str, str]], list[str]]:
        cleaned_cands: list[dict[str, Any]] = []
        for c in candidates:
            txt = INLINE_BOILERPLATE_TAIL_RE.sub("", (c.get("text") or "").strip()).strip(" .…")
            if len(txt) >= 35:
                cc = dict(c)
                cc["text"] = txt
                cleaned_cands.append(cc)
        return super()._rank_passages_neural(query, cleaned_cands, max_bullets=max_bullets)

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = normalize_user_typos_general(text.strip())
        use_web = self.allow_online if allow_web is None else allow_web

        res = super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)

        # Universal upgrade: NEVER leave an open web question on the legacy pre-Brave Wikipedia summary
        # fallback (`EXTRACTIVE_QA_WEB_SUMMARY`) or an unanswered `EXTRACTIVE_QA_WEB` turn!
        route = res.get("route", "")
        ans_low = (res.get("answer") or "").lower()
        is_legacy_wiki_fallback = route == "EXTRACTIVE_QA_WEB_SUMMARY"
        is_failed_web_qa = route == "EXTRACTIVE_QA_WEB" and (
            res.get("verdict") == "UNCERTAIN" or "could not find" in ans_low
        )
        if use_web and (is_legacy_wiki_fallback or is_failed_web_qa):
            return self._escalate_to_public_web(raw, t0)

        return res


def run_tests_048r2(tril: UnifiedTRIL048R2, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)
    has_brave = bool(os.environ.get("BRAVE_API_KEY", "").strip())

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_future_2036_temporal", "in year 2036 robots invaded the Earth. is a fact or a lie?", lambda r: r["verdict"] == "FALSE_FUTURE_CLAIM"),
        ("T4_company_romania_brave", "hi! I want to enstablish a company in Romania. What papers do I need? can you enumerate them for me?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)),
        ("T5_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        (
            "T10_cpp_sdk_monetize_brave",
            "I have a CPP sdk library. I can gain money if I put it on internet and where do I need to upload it for this?",
            lambda r: (
                r["route"] == "EPISTEMIC_WEB_ESCALATION"
                and "sell" in r.get("search_query", "").lower()
                and "honeygain" not in r.get("answer", "").lower()
                and "xbox" not in r.get("answer", "").lower()
                and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)
            ),
        ),
        (
            "T11_vst3_monetize_general",
            "I designed a VST3. whitch online shops alow me to monetize it?",
            lambda r: (
                r["route"] == "EPISTEMIC_WEB_ESCALATION"
                and "vst3" in r.get("search_query", "").lower()
                and "south by southwest" not in r.get("answer", "").lower()
                and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)
            ),
        ),
    ]

    print(f"\n=== NEXUS-048R2 VALIDATION SUITE (11 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        q_info = f" | q='{res['search_query']}' | pages={res.get('pages_read_in_ram', 0)}" if res.get("search_query") else ""
        results.append({
            "id": tid,
            "route": res.get("route"),
            "verdict": res.get("verdict"),
            "search_query": res.get("search_query", ""),
            "pages_read_in_ram": res.get("pages_read_in_ram", 0),
            "providers": res.get("providers_used", []),
            "passed": passed,
        })
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')}{q_info}", flush=True)

    summary = {
        "version": "NEXUS-048R2-UNIFIED-BRAVE-RAM-READER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus048r1_chat.py", "nexus048r2_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-048R2 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
    print(f"Summary saved: {summary_path}", flush=True)
    return summary_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-048R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-048R2 (Unified Brave + RAM Page Reader + GPU Neural Ranker + Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL048R2(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_048r2(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
