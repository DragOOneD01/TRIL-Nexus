"""NEXUS-047: 100% Native Unified TRIL-Nexus + Official Brave Search API (Epistemic Escalation).

Reuses NEXUS-046R2 without modifying any prior delivered files.
Uses `BRAVE_API_KEY` from environment variable (zero hardcoded credentials) alongside 7 free
public providers, prioritizing real public web results (`brave_web`) over dictionary entries on
procedural/open questions (e.g. 'establish a company in Romania — what papers do I need?').
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus031r2_research as r31r2
import nexus034_ephemeral_graph as r34
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r2_chat as base043r2
import nexus046_chat as base046
import nexus046r2_chat as base046r2
from nexus047_brave_search import parallel_safe_search_brave

ROOT = Path(__file__).resolve().parent


class UnifiedTRIL047(base046r2.UnifiedTRIL046R2):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cognitive.fetch_ephemeral_web_parallel = self._safe_parallel_fetch_brave
        self.cognitive.web_timeout_sec = 5.5

    def _safe_parallel_fetch_brave(self, queries: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        if not self.cognitive.allow_online:
            return [], ["offline_mode"]
        return parallel_safe_search_brave(queries, timeout_sec=self.cognitive.web_timeout_sec)

    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        """Escalate to Brave Web Search API + 7 reference providers (filtering out dictionary noise!)."""
        cleaned = r31r2.clean_user_text_r2(raw).strip()
        # Strip leading greetings/fluff so Brave gets a clean, focused web search query!
        focused = re.sub(r"^\s*(?:hi|hello|hey|salut)[!.,\s]*", "", cleaned, flags=re.I)
        focused = re.sub(r"^\s*(?:if\s+)?i\s+want\s+to\s+", "", focused, flags=re.I)
        focused = re.sub(r"\bcan\s+you\s+please\s+enumerate\b", "", focused, flags=re.I).strip(" .?!")
        queries = [focused[:140]]
        for q in base043r2.extract_disambiguated_queries(focused):
            if q.lower() not in {x.lower() for x in queries}:
                queries.append(q)

        web_items, errors = self._safe_parallel_fetch_brave(queries[:2])
        providers_used = sorted({it["provider"] for it in web_items})

        prio = {
            "brave_web": 0, "wikipedia": 1, "duckduckgo": 2,
            "wikidata": 3, "crossref": 4, "openalex": 5, "openlibrary": 6, "wiktionary": 7,
        }
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))

        # Drop bare Wiktionary dictionary entries if real web/encyclopedia results exist!
        non_dict = [it for it in web_items if it.get("provider") != "wiktionary"]
        chosen = non_dict if non_dict else web_items

        ctx_list = [
            {"provider": it["provider"], "title": it.get("title", ""), "text": it.get("text", ""), "url": it.get("url", "")}
            for it in chosen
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

        qa_res = self._extract_web_qa_calibrated(focused, ctx_list)
        top_lines = "\n".join(
            f"  - [{c['provider']}] {c['title']}: {c['text'][:220]}\n    URL: {c['url']}"
            for c in ctx_list[:4]
        )
        if qa_res["answered"]:
            ans = (
                f"Answer (live public web): {qa_res['verdict']}. "
                f"({qa_res['confidence']:.0%} confidence | Source: {qa_res['provider']} — {qa_res['title']})\n"
                f"Top public sources ({', '.join(providers_used)}; 0 bytes saved to disk):\n{top_lines}"
            )
            verdict = qa_res["verdict"]
        else:
            ans = (
                f"Live public web findings ({', '.join(providers_used)}; 0 bytes saved to disk):\n{top_lines}"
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


def run_tests_047(tril: UnifiedTRIL047, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)
    has_brave = bool(os.environ.get("BRAVE_API_KEY", "").strip())

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"])),
        ("T3_future_2036_temporal", "in year 2036 robots invaded the Earth. is a fact or a lie?", lambda r: r["verdict"] == "FALSE_FUTURE_CLAIM"),
        ("T4_company_romania_brave", "hi! I want to enstablish a company in Romania. Can you please enumerate what papers do I need and where I have to send them?", lambda r: r["route"] == "EPISTEMIC_WEB_ESCALATION" and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)),
        ("T5_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T6_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T7_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T8_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T9_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
    ]

    print(f"\n=== NEXUS-047 VALIDATION SUITE (9 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "providers": res.get("providers_used", []), "passed": passed})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')} | providers={res.get('providers_used', [])}", flush=True)

    summary = {
        "version": "NEXUS-047-BRAVE-PUBLIC-WEB",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus047_brave_search.py", "nexus047_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-047 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047 (Official Brave Search API + 7 Safe Providers + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_047(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
