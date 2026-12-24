"""NEXUS-043R2: Disambiguated Multi-Term Web Search + Discourse-Connector Stripping ('but was Jupiter a god?').

Reuses NEXUS-043R1 without modifying any prior delivered files, fixing the exact 2 search/query
issues exposed in live testing:
  1. Strips leading discourse connectors ('but', 'however', 'and', 'so', 'well', 'actually') before
     polar hypothesis generation & search so 'but was Jupiter a god?' -> 'Jupiter was a god.'.
  2. Always puts the combined multi-concept disambiguating query FIRST (e.g. 'Jupiter god') and
     prioritizes Wikipedia/DuckDuckGo encyclopedic summaries before OpenAlex papers in QA!
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus028r13_model as r13_model
import nexus034_ephemeral_graph as r34
import nexus036r1_unified as r36r1
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r1_chat as base043r1

ROOT = Path(__file__).resolve().parent

LEADING_DISCOURSE_RE = re.compile(r"^\s*(?:but|however|and|so|well|actually|wait|then|also)\s+", re.I)


def extract_disambiguated_queries(question: str) -> list[str]:
    """Build disambiguated multi-term search queries FIRST (e.g. 'Jupiter god' before bare 'Jupiter')."""
    q_clean = LEADING_DISCOURSE_RE.sub("", question.strip())
    nlp = r13_model.get_nlp()
    doc = nlp(q_clean)
    content = [
        t.text if t.pos_ == "PROPN" else t.lemma_.lower()
        for t in doc
        if t.is_alpha and not t.is_stop and t.pos_ in ("PROPN", "NOUN") and len(t.text) >= 3
    ]
    # Deduplicate preserving order
    uniq: list[str] = []
    for w in content:
        if w.lower() not in {u.lower() for u in uniq}:
            uniq.append(w)

    queries: list[str] = []
    if len(uniq) >= 2:
        queries.append(" ".join(uniq[:3]))  # e.g. 'Jupiter god' -> hits 'Jupiter (mythology)'!
    if uniq:
        queries.append(uniq[0])
    for extra in r36r1._extract_entity_queries(q_clean):
        if extra.lower() not in {q.lower() for q in queries}:
            queries.append(extra)
    return queries[:3]


class UnifiedTRIL043R2(base043r1.UnifiedTRIL043R1):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Upgrade cognitive engine's open QA to use disambiguated multi-term queries + Wikipedia-first priority!
        self.cognitive._run_open_qa = self._run_open_qa_disambiguated

    def _run_open_qa_disambiguated(self, question: str, premises: list[str], allow_web: bool) -> dict[str, Any]:
        if premises:
            return r36r1.UnifiedCognitiveEngineR1._run_open_qa(self.cognitive, question, premises, allow_web=False)

        queries = extract_disambiguated_queries(question) or [question.rstrip("?").strip()]
        web_items, _ = self.cognitive.fetch_ephemeral_web_parallel(queries)
        providers_used = sorted({it["provider"] for it in web_items})

        # Prioritize Wikipedia & DuckDuckGo encyclopedic summaries before OpenAlex papers!
        prio = {"wikipedia": 0, "duckduckgo": 1, "wikidata": 2, "openalex": 3}
        web_items.sort(key=lambda it: (prio.get(it.get("provider", ""), 9), 0 if queries[0].lower() in (it.get("query") or "").lower() else 1))

        ctx_list = [
            {"provider": it["provider"], "title": it.get("title", ""), "text": it.get("text", "")}
            for it in web_items
            if it.get("text")
        ]
        qa_res = self.cognitive.extract_qa_answer(question, ctx_list)
        if qa_res["answered"]:
            return {
                "route": "EXTRACTIVE_QA_WEB",
                "verdict": qa_res["verdict"],
                "confidence": qa_res["confidence"],
                "providers_used": providers_used,
                "provenance": [qa_res],
                "ephemeral_memory_cleared": True,
                "answer": f"Answer: {qa_res['verdict']}. ({qa_res['confidence']:.0%} confidence | Source: {qa_res['provider']} — {qa_res['title']})",
            }
        return {
            "route": "EXTRACTIVE_QA_WEB",
            "verdict": "UNCERTAIN",
            "confidence": qa_res["confidence"],
            "providers_used": providers_used,
            "provenance": [],
            "ephemeral_memory_cleared": True,
            "answer": f"Answer: I could not find a clear answer in the retrieved sources ({', '.join(providers_used) or 'none'}).",
        }

    def handle_turn(self, text: str, allow_web: bool | None = None, _is_retry: bool = False) -> dict[str, Any]:
        raw = text.strip()
        # Strip leading 'but ' on questions ('but was Jupiter a god?') while preserving 'but I told you...' & 'but Europa is...'!
        if raw.endswith("?") and LEADING_DISCOURSE_RE.match(raw) and not base043r1.TOLD_YOU_RE.search(raw):
            stripped = LEADING_DISCOURSE_RE.sub("", raw).strip()
            if stripped:
                return super().handle_turn(stripped, allow_web=allow_web, _is_retry=_is_retry)
        return super().handle_turn(raw, allow_web=allow_web, _is_retry=_is_retry)


def run_tests_043r2(tril: UnifiedTRIL043R2, out_root: Path) -> Path:
    t0 = time.perf_counter()
    out_dir = out_root / str(time.time_ns())
    out_dir.mkdir(parents=True, exist_ok=True)

    tests = [
        ("T1_hi_intro", "Hi! I am Dragos, your creator", lambda r: "Dragos" in str(r["verdict"]) and "creator" in str(r["verdict"])),
        ("T2_who_am_i", "who am I?", lambda r: "Dragos" in str(r["verdict"]) and "creator" in str(r["verdict"])),
        ("T3_but_was_jupiter_god", "but was Jupiter a god?", lambda r: r["verdict"] in ("YES", ["YES"])),
        ("T4_who_considered_jupiter_god", "who considered Jupiter a god?", lambda r: "roman" in str(r["verdict"]).lower()),
        ("T5_learn_jupiter_planet", "learn this Jupiter is a planet in the solar system", lambda r: r["verdict"] == "LEARNED"),
        ("T6_what_is_jupiter_memory_first", "what is Jupiter?", lambda r: r["route"] == "ACADEMY_MEMORY_FIRST" and "planet" in str(r["verdict"]).lower()),
        ("T7_but_i_told_you_planet", "but I told you is a planet", lambda r: r["route"] == "DIALOG_MEMORY_RECHECK" and "planet" in r["answer"].lower()),
        ("T8_owner_cars", "a car is blue and another is red. I have 100 cars blue but none red. how many cars I have?", lambda r: r["verdict"] == ["100"]),
        ("T9_owner_planes_and_destroy", "one plane is fast but weak defended and punch alot of firepower. the other plane is slow but heavly defended and puch just a bit of firepower. which plane do you think will win in a fight? if I destroy them both, they will survive?", lambda r: r["verdict"] == ["TRADEOFF", "NO"]),
        ("T10_owner_third_ai", "one AI is fast but give bad answers, the second is slow but give good ansers. The third is between them. what does the third?", lambda r: len(r["verdict"]) == 1 and "medium" in r["verdict"][0].lower()),
        ("T11_owner_math_fluff", "I am drinkng coffee right now, please calculate 18 percent of 2500", lambda r: str(r["verdict"]) == "450"),
        ("T12_code_python_loop", "I have for each in n: is this code and if it is in what programming language it is?", lambda r: r["verdict"] == "PYTHON" and r.get("construct") == "LOOP"),
        ("T13_code_4langs_sandbox", "write code to filter positive numbers, square them, and compute their sum", lambda r: r["route"] == "HRL_FRONTIER_ALGOIR_CODE" and r["sandbox"]["pass"]),
        ("T14a_pasta_typo", "do I need Javascrpt to cook pasta?", lambda r: r["verdict"] in ("UNCERTAIN", "NO", ["UNCERTAIN"], ["NO"])),
        ("T14b_pasta_self_correction", "I mean JavaScript not Javascrpt", lambda r: r["verdict"] == "NO" and "corrected_from" in r),
        ("T15_everest_disjunction", "so do I need python to reach on top of the Everest?", lambda r: r["verdict"] == "NO"),
        ("T16_python_in_cpp", "if I write a code in python then I can use it C++ right?", lambda r: r["verdict"] == "NO"),
    ]

    print("\n=== NEXUS-043R2 VALIDATION SUITE (17 INTEGRATED TESTS) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        results.append({"id": tid, "route": res.get("route"), "verdict": res.get("verdict"), "passed": passed, "answer": res.get("answer", "")[:180]})
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | {res.get('answer', '')[:120]}", flush=True)

    summary = {
        "version": "NEXUS-043R2-DISAMBIGUATED-WEB",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {"nexus043r2_chat.py": file_hash(ROOT / "nexus043r2_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-043R2 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-043R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-043R2 (Disambiguated Web + Memory-First Academy + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL043R2(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_043r2(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
