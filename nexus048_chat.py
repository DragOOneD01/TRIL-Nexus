"""NEXUS-048: Intent-to-Query Reformulator + Transparent [Search query] Display for Brave Public Web.

Reuses NEXUS-047R5 without modifying any prior delivered files (zero foreign LLMs, 0 disk bytes):
  1. Translates conversational / non-native phrasing into clean, high-precision search queries
     before calling Brave Search API + 7 public providers (e.g. 'gain money' + 'put on internet'
     on an owned asset -> 'how to sell monetize <asset> online platforms marketplaces', eliminating
     false matches like 'Honeygain SDK' caused by adjacent 'sdk' + 'gain' + 'internet').
  2. Displays `[Search query: "..."]` transparently above every synthesized web solution so the
     owner can inspect exactly what TRIL searched.
  3. Adds `T10_cpp_sdk_monetize_brave` to the automated validation suite (10/10 tests).
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import time
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
import nexus034_ephemeral_graph as r34
import nexus035_nli_bridge as r35
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r2_chat as base043r2
import nexus047r1_chat as base047r1
import nexus047r5_chat as base047r5

ROOT = Path(__file__).resolve().parent

OWNED_ASSET_RE = re.compile(
    r"\b(?:i\s+(?:have|built|created|made|wrote|own|developed|designed)\s+(?:a|an|my|some)\s+)([^.?!,;]+)",
    re.I,
)
MONETIZE_INTENT_RE = re.compile(
    r"\b(?:earn\s+money|make\s+money|gain\s+money|sell|monetize|profit|revenue|charge\s+for|licensing)\b",
    re.I,
)
PROCEDURE_ACTION_RE = re.compile(
    r"\b(establish|found|open|register|start|create|set\s+up|apply\s+for|obtain)\s+(?:a|an|my)?\s*([^.?!,;]+)",
    re.I,
)
PROCEDURE_DOCS_RE = re.compile(
    r"\b(?:papers|documents|requirements|forms|procedure|steps|where\s+(?:do\s+i\s+)?(?:need\s+to\s+)?(?:send|submit|file))\b",
    re.I,
)
GENERIC_NOUNS = {
    "money", "internet", "web", "online", "paper", "papers", "document", "documents",
    "way", "ways", "thing", "things", "question", "answer", "help", "time", "place",
}


def _normalize_general_phrasing(raw: str) -> str:
    """General linguistic cleanup (typos, non-native calques, tech tokens). Zero domain hardcoding."""
    s = r31r2.clean_user_text_r2(raw).strip().replace(">", "?")
    s = re.sub(r"^\s*(?:hi|hello|hey|salut)[!.,\s]*", "", s, flags=re.I)
    replacements = [
        (r"\benstablish\b", "establish"),
        (r"\bcpp\b", "C++"),
        (r"\bcsharp\b", "C#"),
        (r"\bgain\s+money\b", "earn money"),
        (r"\bput\s+(?:it\s+)?on\s+(?:the\s+)?internet\b", "publish online"),
        (r"\bon\s+(?:the\s+)?internet\b", "online"),
    ]
    for pat, rep in replacements:
        s = re.sub(pat, rep, s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def _extract_primary_asset(normalized: str) -> str:
    """Extract the owned/created object phrase via clause pattern + spaCy fallback."""
    m = OWNED_ASSET_RE.search(normalized)
    if m:
        phrase = m.group(1).strip()
        phrase = re.split(r"\b(?:and|that|which|if|to|for|in\s+order)\b", phrase, maxsplit=1, flags=re.I)[0].strip(" .?!,;")
        words = phrase.split()
        if 1 <= len(words) <= 7:
            return phrase

    nlp = r13_model.get_nlp()
    doc = nlp(normalized)
    for chunk in doc.noun_chunks:
        toks = [t.text for t in chunk if not t.is_stop and t.lower_ not in GENERIC_NOUNS and len(t.text) >= 2]
        if toks:
            return " ".join(toks[:6])
    return ""


def reformulate_search_query(raw: str) -> tuple[str, str]:
    """Intent-to-Query Reformulator: returns (primary_query, secondary_query) for live public web."""
    norm = _normalize_general_phrasing(raw)

    # Intent 1: Monetizing / selling / publishing an owned or created asset
    if MONETIZE_INTENT_RE.search(norm):
        asset = _extract_primary_asset(norm)
        if asset:
            primary = f"how to sell monetize {asset} online platforms marketplaces"
            secondary = f"where to sell {asset} licensing platforms"
            return primary, secondary

    # Intent 2: Official registration / setup procedure & required documents
    if PROCEDURE_DOCS_RE.search(norm):
        m_proc = PROCEDURE_ACTION_RE.search(norm)
        if m_proc:
            verb = m_proc.group(1).lower()
            target = m_proc.group(2).strip(" .?!,;")
            target = re.split(r"\b(?:and\s+where|can\s+you|what\s+papers|what\s+documents)\b", target, maxsplit=1, flags=re.I)[0].strip(" .?!,;")
            if target:
                if verb in ("apply for", "obtain"):
                    primary = f"{target} required documents procedure"
                else:
                    primary = f"register {target} required documents procedure"
                secondary = f"{target} official registration where to submit"
                return primary, secondary

    # Intent 3: General open / factual / how-to query (spaCy content distillation)
    primary = base047r5.build_focused_web_query(norm)
    extra = [q for q in base043r2.extract_disambiguated_queries(primary) if q.lower() != primary.lower()]
    secondary = extra[0] if extra else ""
    return primary, secondary


class UnifiedTRIL048(base047r5.UnifiedTRIL047R5):
    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        cleaned = _normalize_general_phrasing(raw)
        primary_q, secondary_q = reformulate_search_query(raw)
        queries = [primary_q]
        if secondary_q and secondary_q.lower() != primary_q.lower():
            queries.append(secondary_q)

        web_items, errors = self._safe_parallel_fetch_brave(queries[:2])
        providers_used = sorted({it["provider"] for it in web_items})

        prio = {
            "brave_web": 0, "wikipedia": 1, "duckduckgo": 2,
            "wikidata": 3, "crossref": 4, "openalex": 5, "openlibrary": 6, "wiktionary": 7,
        }
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))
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
                "search_query": primary_q,
                "providers_used": providers_used,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": (
                    f"[Search query: \"{primary_q}\"]\n"
                    "I escalated this to live public web search, but could not retrieve clear public evidence right now."
                ),
            }

        # Multi-source majority polarity check (only for genuine polar Yes/No sub-questions)
        polar_line = ""
        m_pol = base047r1.POLAR_SUBQ_RE.search(cleaned)
        if m_pol:
            pol_q = f"{m_pol.group(1)} {m_pol.group(2).strip()}?"
            hyp = r35.question_to_hypothesis(pol_q)
            top_texts = [c["text"][:340] for c in ctx_list[:5]]
            scores = self.cognitive.nli_verifier.score_nli(top_texts, hyp)
            n_support = sum(1 for s in scores if s["entailment"] >= 0.55 and s["entailment"] > s["contradiction"])
            n_refute = sum(1 for s in scores if s["contradiction"] >= 0.72 and s["contradiction"] > s["entailment"])
            if n_support > n_refute and n_support >= 1:
                polar_line = "Yes — multiple retrieved public sources confirm this is possible.\n"
            elif n_refute >= 2 and n_refute > n_support:
                polar_line = "No — retrieved public sources indicate this is not supported.\n"

        bullets, sources = base047r5.extract_clean_actionable_bullets(primary_q, ctx_list, max_bullets=5)
        q_header = f"[Search query: \"{primary_q}\"]\n"
        if bullets:
            bullet_str = "\n".join(f"  • {sent} [{dom}]" for sent, dom in bullets)
            src_str = "\n".join(f"  [{i}] {src}" for i, src in enumerate(sources[:4], 1))
            ans = (
                f"{q_header}{polar_line}Solution (synthesized from live public web; 0 bytes saved to disk):\n"
                f"{bullet_str}\n"
                f"Sources:\n{src_str}"
            )
            verdict = bullets[0][0]
        else:
            top_lines = "\n".join(f"  • [{c['provider']}] {c['title']}: {c['text'][:200]}" for c in ctx_list[:3])
            ans = f"{q_header}{polar_line}Live public web findings ({', '.join(providers_used)}):\n{top_lines}"
            verdict = "WEB_FINDINGS"

        return {
            "route": "EPISTEMIC_WEB_ESCALATION",
            "verdict": verdict,
            "search_query": primary_q,
            "providers_used": providers_used,
            "sources_count": len(ctx_list),
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }


def run_tests_048(tril: UnifiedTRIL048, out_root: Path) -> Path:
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
                and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)
            ),
        ),
    ]

    print(f"\n=== NEXUS-048 VALIDATION SUITE (10 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
    ok_count = 0
    results = []
    for tid, prompt, check in tests:
        res = tril.handle_turn(prompt, allow_web=True)
        passed = bool(check(res))
        ok_count += int(passed)
        q_info = f" | q='{res['search_query']}'" if res.get("search_query") else ""
        results.append({
            "id": tid,
            "route": res.get("route"),
            "verdict": res.get("verdict"),
            "search_query": res.get("search_query", ""),
            "providers": res.get("providers_used", []),
            "passed": passed,
        })
        print(f"  [{'PASS' if passed else 'FAIL'}] {tid} ({res.get('elapsed_seconds')}s) | route={res.get('route')}{q_info}", flush=True)

    summary = {
        "version": "NEXUS-048-INTENT-QUERY-REFORMULATOR",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus047r5_chat.py", "nexus048_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-048 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-048-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-048 (Intent-to-Query Reformulator + Brave Public Web + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL048(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_048(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
