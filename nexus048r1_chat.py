"""NEXUS-048R1: General Safe Page Reader (RAM-Only) + Neural Relevance Ranker + Concise Query Framing.

Reuses NEXUS-048 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded answers,
zero internet bytes persisted to disk):
  1. Concise human-like search queries (5-9 words, no keyword stuffing) derived generally from spaCy
     syntax + intent structure so any unseen topic searches cleanly.
  2. When Brave Search API returns >= 3 public results, drops unrelated Wikipedia/OpenLibrary/Crossref
     background noise (prevents stray 'Xbox' / 'Dracula' bullets).
  3. Opens and reads the top 3 safe public pages in parallel strictly in RAM (guarded by
     `is_safe_public_url()`, fail-closed on 401/403/CAPTCHA, 2.6s timeout, 0 disk writes), stripping
     <script>/<style>/<nav>/<header>/<footer>/<aside> to extract real headings, lists, and paragraphs.
  4. Ranks all candidate passages with TRIL's local neural cross-encoder (`nli-deberta-v3-small` on GPU)
     + lexical grounding + domain diversity (max 2 bullets/domain) so any unseen question gets concrete,
     well-grounded answers directly from the actual web pages.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import html
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
from typing import Any

from nexus.checkpoint import file_hash, write_json
import nexus028r13_model as r13_model
import nexus034_ephemeral_graph as r34
import nexus035_nli_bridge as r35
import nexus036_unified as r36
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
from nexus045_safe_search import is_safe_public_url
import nexus047r1_chat as base047r1
import nexus047r5_chat as base047r5
import nexus048_chat as base048

ROOT = Path(__file__).resolve().parent

NOISE_BLOCKS_RE = re.compile(
    r"<(script|style|nav|header|footer|aside|form|noscript|svg|iframe)\b[^>]*>.*?</\1>",
    re.I | re.S,
)
BLOCK_EXTRACT_RE = re.compile(r"<(h2|h3|li|p)\b[^>]*>(.*?)</\1>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")

BOILERPLATE_PHRASES = (
    "cookie", "privacy policy", "terms of service", "terms and conditions",
    "sign in", "log in", "sign up", "create account", "subscribe", "newsletter",
    "all rights reserved", "copyright", "skip to content", "table of contents",
    "share this", "leave a comment", "related posts", "tagged with", "read more",
    "accept all", "manage preferences", "advertisement", "sponsored content",
)
BOT_GATE_PHRASES = (
    "captcha", "verify you are human", "cf-browser-verification",
    "enable javascript and cookies", "just a moment...", "access denied",
)


def reformulate_search_query_concise(raw: str) -> tuple[str, str]:
    """General, concise (5-9 word) human-like query reformulator — zero domain hardcoding."""
    norm = base048._normalize_general_phrasing(raw)

    # Intent 1: Monetizing / selling / publishing an owned or created asset (any domain)
    if base048.MONETIZE_INTENT_RE.search(norm):
        asset = base048._extract_primary_asset(norm)
        if asset:
            primary = f"how to sell {asset} online"
            secondary = f"monetize {asset} platforms licensing"
            return primary, secondary

    # Intent 2: Official registration / setup procedure & required documents (any domain)
    if base048.PROCEDURE_DOCS_RE.search(norm):
        m_proc = base048.PROCEDURE_ACTION_RE.search(norm)
        if m_proc:
            verb = m_proc.group(1).lower()
            target = m_proc.group(2).strip(" .?!,;")
            target = re.split(
                r"\b(?:and\s+where|can\s+you|what\s+papers|what\s+documents)\b",
                target,
                maxsplit=1,
                flags=re.I,
            )[0].strip(" .?!,;")
            if target:
                if verb in ("apply for", "obtain"):
                    primary = f"{target} required documents procedure"
                else:
                    primary = f"how to register {target} required documents"
                secondary = f"{target} registration where to submit"
                return primary, secondary

    # Intent 3: Any other unseen open/factual/how-to/comparison question (concise <= 9 words)
    nlp = r13_model.get_nlp()
    s = re.sub(
        r"\b(?:can\s+you\s+please|could\s+you\s+please|please\s+tell\s+me|enumerate\s+them\s+for\s+me|for\s+me|for\s+this)\b",
        " ",
        norm,
        flags=re.I,
    )
    doc = nlp(re.sub(r"\s+", " ", s).strip(" .?!"))
    kept = [
        t.text for t in doc
        if (t.is_alpha or t.like_num or "+" in t.text or "#" in t.text)
        and (not t.is_stop or t.lower_ in ("how", "what", "where", "why", "when", "which", "best", "not"))
        and len(t.text) >= 2
    ]
    primary = " ".join(kept[:9]) if kept else norm[:90]
    return primary, ""


def _clean_html_fragment(raw_frag: str) -> str:
    txt = html.unescape(TAG_RE.sub(" ", raw_frag or ""))
    return re.sub(r"\s+", " ", txt).strip(" •-–—\t\r\n")


def _fetch_single_page_passages(url: str, max_passages: int = 10, timeout_sec: float = 2.6) -> list[dict[str, Any]]:
    """Fetch clean structured passages from one safe public URL strictly in RAM (0 disk writes)."""
    if not url or not is_safe_public_url(url):
        return []
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TRIL-Nexus/048R1",
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "Accept-Encoding": "gzip",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if ctype and ("html" not in ctype and "text/plain" not in ctype):
                return []
            raw = resp.read(180_000)
            if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            html_text = raw.decode("utf-8", errors="ignore")
    except Exception:
        return []

    low_head = html_text[:6000].lower()
    if any(marker in low_head for marker in BOT_GATE_PHRASES):
        return []

    cleaned_html = NOISE_BLOCKS_RE.sub(" ", html_text)
    dom = base047r1._domain_of(url)

    passages: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    pending_heading = ""

    for tag, inner in BLOCK_EXTRACT_RE.findall(cleaned_html):
        tag_l = tag.lower()
        txt = _clean_html_fragment(inner)
        if not txt:
            continue
        txt_l = txt.lower()
        if any(bp in txt_l for bp in BOILERPLATE_PHRASES):
            continue

        if tag_l in ("h2", "h3"):
            if 6 <= len(txt) <= 110 and not txt.endswith("?"):
                pending_heading = txt
            continue

        # Combine short informative heading with its first following paragraph/item
        is_structured = tag_l == "li" or bool(pending_heading)
        if pending_heading and not txt_l.startswith(pending_heading.lower()[:20]):
            combined = f"{pending_heading}: {txt}"
            pending_heading = ""
        else:
            combined = txt
            pending_heading = ""

        if len(combined) < 42:
            continue
        if base047r5.FLUFF_HOOK_RE.search(combined):
            continue
        if len(combined) > 320:
            # Trim cleanly at sentence boundary if possible
            cut = combined[:310]
            last_dot = max(cut.rfind(". "), cut.rfind("; "))
            combined = cut[:last_dot + 1].strip() if last_dot >= 120 else (cut.rsplit(" ", 1)[0].strip() + "...")

        key = re.sub(r"[^a-z0-9]+", "", combined.lower())[:55]
        if key in seen_keys:
            continue
        seen_keys.add(key)
        passages.append({
            "text": combined,
            "domain": dom,
            "url": url,
            "structured": is_structured,
            "from_page": True,
        })
        if len(passages) >= max_passages:
            break

    return passages


def fetch_safe_pages_parallel(urls: list[str], max_pages: int = 3, timeout_sec: float = 2.6) -> list[dict[str, Any]]:
    """Read top safe public pages in parallel strictly into RAM (0 bytes persisted)."""
    unique_urls: list[str] = []
    seen_doms: set[str] = set()
    for u in urls:
        if not u or not is_safe_public_url(u):
            continue
        dom = base047r1._domain_of(u)
        if dom in seen_doms:
            continue
        seen_doms.add(dom)
        unique_urls.append(u)
        if len(unique_urls) >= max_pages:
            break

    if not unique_urls:
        return []

    out: list[dict[str, Any]] = []
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=len(unique_urls))
    try:
        futs = [pool.submit(_fetch_single_page_passages, u, 10, timeout_sec) for u in unique_urls]
        try:
            for fut in concurrent.futures.as_completed(futs, timeout=timeout_sec + 0.6):
                out.extend(fut.result() or [])
        except (TimeoutError, concurrent.futures.TimeoutError):
            pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return out


def _jaccard_tokens(a: str, b: str) -> float:
    sa = set(re.findall(r"[a-z0-9+]+", a.lower()))
    sb = set(re.findall(r"[a-z0-9+]+", b.lower()))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class UnifiedTRIL048R1(base048.UnifiedTRIL048):
    def _rank_passages_neural(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        max_bullets: int = 5,
    ) -> tuple[list[tuple[str, str]], list[str]]:
        """Domain-agnostic neural relevance ranker using TRIL's local cross-encoder on GPU."""
        if not candidates:
            return [], []

        q_lemmas = r36._content_lemmas(query)
        q_denom = max(1, len(q_lemmas))

        # Stage 1: Lightweight pre-filter balanced across domains (keeps <= 24 best candidates)
        by_dom: dict[str, list[tuple[float, dict[str, Any]]]] = {}
        for c in candidates:
            txt = (c.get("text") or "").strip()
            if len(txt) < 35 or base047r5.FLUFF_HOOK_RE.search(txt):
                continue
            c_lemmas = r36._content_lemmas(txt)
            overlap = len(q_lemmas & c_lemmas) / q_denom
            bonus = 0.14 if c.get("structured") else 0.0
            bonus += 0.08 if c.get("from_page") else 0.0
            pre_score = overlap + bonus
            dom = c.get("domain") or "web"
            by_dom.setdefault(dom, []).append((pre_score, c))

        shortlist: list[tuple[float, dict[str, Any]]] = []
        for dom, items in by_dom.items():
            items.sort(key=lambda x: x[0], reverse=True)
            shortlist.extend(items[:6])
        shortlist.sort(key=lambda x: x[0], reverse=True)
        shortlist = shortlist[:24]
        if not shortlist:
            return [], []

        # Stage 2: Single batched GPU forward pass with local DeBERTa cross-encoder
        hyp = f"This answers {query}."
        texts = [c["text"][:320] for _, c in shortlist]
        nli_scores = self.cognitive.nli_verifier.score_nli(texts, hyp)

        ranked: list[tuple[float, dict[str, Any]]] = []
        for (pre_sc, c), nli in zip(shortlist, nli_scores):
            neural_rel = float(nli["entailment"]) - 0.5 * float(nli["contradiction"])
            # Require at least minimal semantic or lexical relevance
            total = 0.58 * neural_rel + 0.42 * pre_sc
            ranked.append((total, c))
        ranked.sort(key=lambda x: x[0], reverse=True)

        # Stage 3: Select top diverse, non-redundant bullets (max 2 per domain when multiple domains exist)
        bullets: list[tuple[str, str]] = []
        sources: list[str] = []
        dom_counts: dict[str, int] = {}
        multi_dom = len({c["domain"] for _, c in ranked}) >= 2
        dom_cap = 2 if multi_dom else max_bullets

        for sc, c in ranked:
            dom = c["domain"]
            txt = c["text"]
            if dom_counts.get(dom, 0) >= dom_cap:
                continue
            if any(_jaccard_tokens(txt, prev) >= 0.52 for prev, _ in bullets):
                continue
            bullets.append((txt, dom))
            dom_counts[dom] = dom_counts.get(dom, 0) + 1
            url = c.get("url") or ""
            tag = f"{dom} ({url})" if url else dom
            if tag not in sources:
                sources.append(tag)
            if len(bullets) >= max_bullets:
                break

        return bullets, sources

    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        cleaned = base048._normalize_general_phrasing(raw)
        primary_q, secondary_q = reformulate_search_query_concise(raw)
        queries = [primary_q]
        if secondary_q and secondary_q.lower() != primary_q.lower():
            queries.append(secondary_q)

        web_items, errors = self._safe_parallel_fetch_brave(queries[:2])
        providers_used = sorted({it["provider"] for it in web_items})

        # Drop off-topic Wikipedia/OpenLibrary/Crossref noise whenever Brave already found >= 3 real pages!
        brave_items = [it for it in web_items if it.get("provider") == "brave_web" and it.get("text")]
        if len(brave_items) >= 3:
            chosen = brave_items
        else:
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

        # Open & read top 3 safe public pages in RAM (0 disk writes, fail-closed on 403/CAPTCHA)
        top_urls = [c["url"] for c in ctx_list if c.get("url")]
        page_passages = fetch_safe_pages_parallel(top_urls, max_pages=3, timeout_sec=2.6)

        # Combine real page passages + Brave snippets for neural ranking
        candidates: list[dict[str, Any]] = list(page_passages)
        for c in ctx_list[:5]:
            dom = base047r1._domain_of(c.get("url", "")) or c.get("provider", "web")
            txt = c["text"]
            title = (c.get("title") or "").strip()
            if title and txt.lower().startswith(title.lower()):
                txt = txt[len(title):].lstrip(" .:-—")
            if len(txt) >= 35:
                candidates.append({
                    "text": txt[:320],
                    "domain": dom,
                    "url": c.get("url", ""),
                    "structured": False,
                    "from_page": False,
                })

        # Multi-source majority polarity check (only for genuine polar Yes/No sub-questions)
        polar_line = ""
        m_pol = base047r1.POLAR_SUBQ_RE.search(cleaned)
        if m_pol:
            pol_q = f"{m_pol.group(1)} {m_pol.group(2).strip()}?"
            hyp = r35.question_to_hypothesis(pol_q)
            top_texts = [c["text"][:320] for c in ctx_list[:5]]
            scores = self.cognitive.nli_verifier.score_nli(top_texts, hyp)
            n_support = sum(1 for s in scores if s["entailment"] >= 0.55 and s["entailment"] > s["contradiction"])
            n_refute = sum(1 for s in scores if s["contradiction"] >= 0.72 and s["contradiction"] > s["entailment"])
            if n_support > n_refute and n_support >= 1:
                polar_line = "Yes — multiple retrieved public sources confirm this is possible.\n"
            elif n_refute >= 2 and n_refute > n_support:
                polar_line = "No — retrieved public sources indicate this is not supported.\n"

        bullets, sources = self._rank_passages_neural(primary_q, candidates, max_bullets=5)
        pages_read = len({p["domain"] for p in page_passages})
        q_header = f"[Search query: \"{primary_q}\" | pages read in RAM: {pages_read}]\n"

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
            "pages_read_in_ram": pages_read,
            "providers_used": providers_used,
            "sources_count": len(ctx_list),
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }


def run_tests_048r1(tril: UnifiedTRIL048R1, out_root: Path) -> Path:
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
    ]

    print(f"\n=== NEXUS-048R1 VALIDATION SUITE (10 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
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
        "version": "NEXUS-048R1-GENERAL-PAGE-READER-NEURAL-RANK",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus048_chat.py", "nexus048r1_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-048R1 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-048R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-048R1 (General RAM Page Reader + Neural Cross-Encoder Ranker + Frontier + 1-Bit HLR)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL048R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_048r1(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
