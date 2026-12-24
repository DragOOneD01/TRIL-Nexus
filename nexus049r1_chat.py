"""NEXUS-049R1: Explicit `learn this:` vs `learn ... from the internet` Separation + Script Filter.

Reuses NEXUS-049 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded answers,
zero internet bytes persisted to disk):
  1. Separates explicit user-taught lessons (`learn this: <fact>`, `remember this: <fact>`) from
     web-assisted domain learning (`learn this from the internet: <topic>`, `learn <topic> from the
     internet`, `deepen <topic>`), preventing the neural router from sending direct `learn this:`
     lessons with technical terms (like 'GTX 1060 6GB GPU') to Brave Search.
  2. Filters out non-Latin passages (e.g. Korean/CJK/Cyrillic) when the user's query is in Latin
     script so synthesized web answers stay cleanly readable.
  3. Fixes `T9_everest_disjunction` verdict check (`"NO"` or `["NO"]`) and adds `T15_learn_this_tech`
     + `T16_recall_tech_academy` (16/16 automated validation tests).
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
import nexus041_chat as base041
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus048r2_chat as base048r2
import nexus049_chat as base049

ROOT = Path(__file__).resolve().parent

LEARN_FROM_WEB_RE_1 = re.compile(
    r"^\s*(?:learn\s+(?:this\s+)?from\s+(?:the\s+)?(?:internet|web)|deepen|aprofundate)\s*[:,-]?\s*(.+)$",
    re.I,
)
LEARN_FROM_WEB_RE_2 = re.compile(
    r"^\s*learn\s+(?:about\s+)?(.+?)\s+from\s+(?:the\s+)?(?:internet|web)[.?!\s]*$",
    re.I,
)
DIRECT_LEARN_THIS_RE = re.compile(
    r"^\s*(?:learn\s+this|remember\s+this|remember\s+that|academy\s+learn)\s*[:,-]\s*(.+)$",
    re.I,
)


def _is_latin_char(ch: str) -> bool:
    o = ord(ch)
    # Basic Latin + Latin-1 Supplement + Latin Extended-A/B (covers English, Romanian, EU languages)
    return (0x0041 <= o <= 0x007A) or (0x00C0 <= o <= 0x024F)


def _latin_alpha_ratio(text: str) -> float:
    alphas = [ch for ch in text if ch.isalpha()]
    if not alphas:
        return 1.0
    return sum(1 for ch in alphas if _is_latin_char(ch)) / len(alphas)


class UnifiedTRIL049R1(base049.UnifiedTRIL049):
    def _rank_passages_neural_r3(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        max_bullets: int = 5,
    ) -> tuple[list[tuple[str, str]], list[str]]:
        if _latin_alpha_ratio(query) >= 0.80:
            candidates = [c for c in candidates if _latin_alpha_ratio(c.get("text", "")) >= 0.78]
        return super()._rank_passages_neural_r3(query, candidates, max_bullets=max_bullets)

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = base048r2.normalize_user_typos_general(text.strip())
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Explicit web-assisted domain learning ('learn this from the internet: <topic>' / 'learn <X> from the internet')
        m_web = LEARN_FROM_WEB_RE_1.match(raw) or LEARN_FROM_WEB_RE_2.match(raw)
        if m_web:
            topic = m_web.group(1).strip(" .?!:")
            if not _is_retry:
                self.prev_user_turn = raw
            if not use_web:
                return {
                    "route": "ACADEMY_DEEPEN_DOMAIN",
                    "verdict": "OFFLINE",
                    "elapsed_seconds": round(time.perf_counter() - t0, 2),
                    "answer": f"Offline mode is active — cannot learn '{topic}' from the internet right now.",
                }
            res = self.academy.deepen_domain(topic, self._safe_parallel_fetch_brave)
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        # 2. Explicit direct user-taught lesson ('learn this: <fact>' / 'remember this: <fact>')
        # Never send direct user-taught lessons to Brave to argue with the user!
        m_direct = DIRECT_LEARN_THIS_RE.match(raw)
        if m_direct:
            lesson = m_direct.group(1).strip()
            if not _is_retry:
                self.prev_user_turn = raw
            res = self.academy.teach(lesson)
            res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return res

        return super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)


def run_tests_049r1(tril: UnifiedTRIL049R1, out_root: Path) -> Path:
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
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] in ("NO", ["NO"])),
        (
            "T10_cpp_sdk_monetize_brave",
            "I have a CPP sdk library. I can gain money if I put it on internet and where do I need to upload it for this?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "honeygain" not in r.get("answer", "").lower(),
        ),
        (
            "T11_vst3_monetize_general",
            "I designed a VST3. whitch online shops alow me to monetize it?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and "vst3" in r.get("search_query", "").lower(),
        ),
        (
            "T12_game_publish_general",
            "I have built a game. which platforms alow me to sell it?",
            lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and any(p in r.get("answer", "").lower() for p in ("steam", "epic", "itch.io", "gog")),
        ),
        (
            "T13_cpp_resource_manager_design",
            "can you please design me pseudo code in C++ for a resorce manager?",
            lambda r: r["route"] == "TRIL_ARCH_IR_CODE_DESIGN" and r.get("language") == "cpp" and "class ResourceManager" in r.get("answer", ""),
        ),
        (
            "T14_python_event_bus_design",
            "can you design an event bus class in Python?",
            lambda r: r["route"] == "TRIL_ARCH_IR_CODE_DESIGN" and r.get("language") == "python" and "class EventBus" in r.get("answer", ""),
        ),
        (
            "T15_learn_this_tech",
            "learn this: Project Wall-E runs natively on a GTX 1060 6GB GPU.",
            lambda r: r["route"] == "ACADEMY_LEARN_THIS" and r["verdict"] == "LEARNED",
        ),
        (
            "T16_recall_tech_academy",
            "Does Project Wall-E run on a GTX 1060?",
            lambda r: r["route"] == "ACADEMY_MEMORY_HLR" and r["verdict"] in ("YES", ["YES"]),
        ),
    ]

    print(f"\n=== NEXUS-049R1 VALIDATION SUITE (16 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | verdict={str(res.get('verdict'))[:60]}", flush=True)

    summary = {
        "version": "NEXUS-049R1-ACADEMY-LEARN-SPLIT-SCRIPT-FILTER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus049_chat.py", "nexus049r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-049R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-049R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-049R1 (TRIL-ArchIR + Academy Direct/Web Split + Script Filter + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL049R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_049r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
