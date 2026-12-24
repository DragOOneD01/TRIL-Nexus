"""NEXUS-046: Universal Epistemic Escalation + Native Temporal Clock Check + 8-Provider Public Web.

Reuses NEXUS-045 without modifying any prior delivered files, adding 3 core cognitive upgrades:
  1. Native Temporal Reality Check: compares past-tense event claims against `datetime.now().year`
     ('in year 2036 robots invaded the Earth. is a fact or a lie?' -> future year cannot be a past fact!).
  2. Universal Epistemic Escalation: whenever `online=True` and ANY local/offline route returns
     `UNCERTAIN` without searching the internet (like 'if I want to found a company in Romania, what
     papers do I need?'), TRIL AUTOMATICALLY escalates to live 8-provider safe public web search!
  3. Real Public Web Search (`web_search` via DuckDuckGo public HTML + `is_safe_public_url()` guard)
     alongside Wikipedia, Wikidata, DuckDuckGo IA, Wiktionary, OpenLibrary, OpenAlex, and Crossref.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r2_chat as base043r2
import nexus045_chat as base045
from nexus046_public_web import parallel_safe_search_8

ROOT = Path(__file__).resolve().parent

YEAR_RE = re.compile(r"\b(?:in\s+(?:the\s+)?year\s+|in\s+)((?:19|20|21)\d{2})\b", re.I)
FACT_OR_LIE_RE = re.compile(r"\b(?:fact\s+or\s+(?:a\s+)?lie|true\s+or\s+false|real\s+or\s+fake|did\s+that\s+happen)\b", re.I)
PAST_EVENT_RE = re.compile(r"\b(?:invaded|happened|occurred|landed|started|ended|died|won|destroyed|collapsed|built|discovered)\b", re.I)


def check_temporal_impossibility(text: str) -> dict[str, Any] | None:
    """Detect past-tense claims anchored to a future year relative to the real system clock."""
    m = YEAR_RE.search(text)
    if not m:
        return None
    year = int(m.group(1))
    now_year = datetime.now().year
    if year > now_year and (PAST_EVENT_RE.search(text) or FACT_OR_LIE_RE.search(text)):
        return {
            "route": "NATIVE_TEMPORAL_REALITY_CHECK",
            "verdict": "FALSE_FUTURE_CLAIM",
            "year_mentioned": year,
            "current_year": now_year,
            "providers_used": [],
            "ephemeral_memory_cleared": True,
            "answer": (
                f"No — that cannot be a fact (it is false/fictional as a past event). "
                f"The current year is {now_year}, so year {year} is still in the future and has not happened yet."
            ),
        }
    return None


class UnifiedTRIL046(base045.UnifiedTRIL045):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Upgrade parallel web fetcher to 8 safe public providers (including real public web search!)
        self.cognitive.fetch_ephemeral_web_parallel = self._safe_parallel_fetch_8
        self.cognitive.web_timeout_sec = 5.5

    def _safe_parallel_fetch_8(self, queries: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        if not self.cognitive.allow_online:
            return [], ["offline_mode"]
        return parallel_safe_search_8(queries, timeout_sec=self.cognitive.web_timeout_sec)

    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        """Escalate an UNCERTAIN local query to live 8-provider public web search with attributed summary."""
        queries = base043r2.extract_disambiguated_queries(raw)
        # Also include the cleaned question itself as a direct public web query for procedural questions!
        direct_q = re.sub(r"^\s*if\s+i\s+want\s+to\s+", "", raw.strip(), flags=re.I).rstrip("?").strip()
        search_qs = [direct_q] + [q for q in queries if q.lower() != direct_q.lower()]
        web_items, errors = self._safe_parallel_fetch_8(search_qs[:2])
        providers_used = sorted({it["provider"] for it in web_items})

        # Prioritize real public web search & Wikipedia/DuckDuckGo for procedural/open questions
        prio = {"web_search": 0, "wikipedia": 1, "duckduckgo": 2, "wikidata": 3, "wiktionary": 4, "openlibrary": 5, "crossref": 6, "openalex": 7}
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))

        ctx_list = [
            {"provider": it["provider"], "title": it.get("title", ""), "text": it.get("text", ""), "url": it.get("url", "")}
            for it in web_items
            if it.get("text")
        ]
        if not ctx_list:
            return {
                "route": "EPISTEMIC_WEB_ESCALATION",
                "verdict": "UNCERTAIN",
                "providers_used": providers_used,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": "I escalated this to live public web search, but could not retrieve clear public evidence right now.",
            }

        # Try calibrated SQuAD2 extraction first; always include top 2-3 attributed public findings!
        qa_res = self._extract_web_qa_calibrated(raw, ctx_list)
        top_lines = "\n".join(
            f"  - [{c['provider']}] {c['title']}: {c['text'][:180]} ({c['url']})"
            for c in ctx_list[:3]
        )
        if qa_res["answered"]:
            ans = (
                f"Answer (escalated to live public web): {qa_res['verdict']}. "
                f"({qa_res['confidence']:.0%} confidence | Source: {qa_res['provider']} — {qa_res['title']})\n"
                f"Public sources checked ({', '.join(providers_used)}):\n{top_lines}"
            )
            verdict = qa_res["verdict"]
        else:
            ans = (
                f"I escalated to live public web search ({', '.join(providers_used)}; 0 bytes saved to disk). "
                f"Here are the top public findings:\n{top_lines}"
            )
            verdict = "WEB_FINDINGS"

        return {
            "route": "EPISTEMIC_WEB_ESCALATION",
            "verdict": verdict,
            "providers_used": providers_used,
            "sources_count": len(ctx_list),
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = text.strip()
        use_web = self.allow_online if allow_web is None else allow_web

        # 1. Native Temporal Reality Check ('in year 2036 robots invaded Earth. is a fact or a lie?')
        temp_res = check_temporal_impossibility(raw)
        if temp_res is not None:
            if not _is_retry:
                self.prev_user_turn = raw
            temp_res["elapsed_seconds"] = round(time.perf_counter() - t0, 2)
            return temp_res

        # 2. Procedural 'if I want to ..., what/how ...?' -> NEVER trap in offline counterfactual!
        if use_web and re.match(r"^\s*if\s+i\s+want\s+to\b", raw, re.I) and base044.WH_ANYWHERE_RE.search(raw):
            if not _is_retry:
                self.prev_user_turn = raw
            return self._escalate_to_public_web(raw, t0)

        res = super().handle_turn(raw, allow_web=use_web, _is_retry=_is_retry)

        # 3. Universal Epistemic Escalation: if online and local route returned UNCERTAIN without searching web -> ESCALATE!
        verdict = res.get("verdict")
        is_uncertain = verdict == "UNCERTAIN" or verdict == ["UNCERTAIN"]
        searched_web = bool(res.get("providers_used")) or any(
            sa.get("providers_used") for sa in res.get("sub_answers", []) if isinstance(sa, dict)
        )
        if use_web and is_uncertain and not searched_web and res.get("route") != "SESSION_IDENTITY_MEMORY":
            return self._escalate_to_public_web(raw, t0)

        return res


def run_tests_046(tril: UnifiedTRIL046, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_future_2036_temporal", "in year 2036 robots invaded the Earth. is a fact or a lie?", lambda r: r["verdict"] == "FALSE_FUTURE_CLAIM"),
        ("T4_company_romania_web_escalation", "if I want to found a company in Romania, what papers do I need?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and len(r.get("providers_used", [])) >= 1),
        ("T5_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        ("T10_but_was_jupiter_god", "but was Jupiter a god?", lambda r: r["verdict"] in ("YES", ["YES"])),
    ]

    print("\n=== NEXUS-046 VALIDATION SUITE (10 INTEGRATED TESTS, 8-PROVIDER PUBLIC WEB + ESCALATION) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "providers": res.get("providers_used", []), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | providers={res.get('providers_used', [])}", flush=True)

    summary = {
        "version": "NEXUS-046-EPISTEMIC-ESCALATION-WEB",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus046_public_web.py", "nexus046_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-046 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-046-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-046 (Epistemic Escalation + Temporal Clock + 8-Provider Public Web)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL046(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_046(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
