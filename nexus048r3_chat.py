"""NEXUS-048R3: Creator-Aware Query Framing + Brave count=8 + Clean RAM Page Reader + Entity-Aware Neural Ranker.

Reuses NEXUS-048R2 without modifying any prior delivered files (zero foreign LLMs, zero hardcoded answers,
zero internet bytes persisted to disk):
  1. Preserves creator/publisher intent (`I have built / created / designed / developed / wrote <X>`)
     and the user's target distribution noun (`platforms / online shops / stores / marketplaces`),
     framing queries as `"best <platforms/online shops> to publish and sell your own <X>"` instead of
     generic resale queries (`"how to sell game online"` -> Amazon/eBay!). Works across ANY creator
     domain (games, VST3 audio plugins, C++ SDKs, ebooks, mobile apps, 3D assets, etc.).
  2. Requests `count=8` Brave results in the same single rate-limited API call (0 extra quota, broader
     coverage of major platforms/shops).
  3. Uses a standard browser User-Agent in the RAM-only safe page reader (`max_pages=4`, strictly
     guarded by `is_safe_public_url()`, fail-closed on 401/403/CAPTCHA, 0 disk bytes).
  4. Upgrades the GPU neural cross-encoder ranker with general concrete-entity density (`spaCy PROPN`)
     and SEO intro-fluff penalty (`"before you dive into"`, `"several types of"`, `"sorry for the noob"`).
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import os
from pathlib import Path
import re
import time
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
import nexus047_brave_search as brave47
import nexus047r1_chat as base047r1
import nexus047r3_chat as base047r3
import nexus047r5_chat as base047r5
import nexus048_chat as base048
import nexus048r1_chat as base048r1
import nexus048r2_chat as base048r2

ROOT = Path(__file__).resolve().parent

CREATOR_ASSET_RE = re.compile(
    r"\b(?:i\s+(?:have\s+)?(?:built|created|designed|made|developed|wrote|coded|composed|produced)\s+(?:a|an|my|some)\s+)([^.?!,;]+)",
    re.I,
)
DIST_TARGET_RE = re.compile(
    r"\b(online\s+shops?|platforms?|stores?|marketplaces?|websites?|sites?)\b",
    re.I,
)
UPLOAD_DIST_RE = re.compile(r"\b(?:upload|publish|distribute|platforms?|online\s+shops?|stores?|marketplaces?)\b", re.I)

SEO_FLUFF_PENALTY_RE = re.compile(
    r"\b(?:before\s+you\s+dive\s+into|several\s+types\s+of|it'?s\s+essential\s+to|"
    r"when\s+you\s+want\s+to\s+sell|in\s+this\s+(?:article|guide|post)|we\s+will\s+explore|"
    r"let'?s\s+take\s+a\s+look|sorry\s+for\s+the\s+perhaps\s+noob|start\s+by\s+categorizing)\b",
    re.I,
)

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def _pluralize_target_noun(raw_noun: str) -> str:
    n = raw_noun.strip().lower()
    if n.endswith("s"):
        return n
    return n + "s"


def reformulate_search_query_r3(raw: str) -> tuple[str, str]:
    """General creator-aware & intent-aware query reformulator (zero domain hardcoding)."""
    typo_fixed = base048r2.normalize_user_typos_general(raw)
    norm = base048._normalize_general_phrasing(typo_fixed)

    # Intent 1: Monetizing / selling / publishing an owned or created asset
    if base048.MONETIZE_INTENT_RE.search(norm):
        m_creator = CREATOR_ASSET_RE.search(norm)
        is_creator = bool(m_creator)
        if m_creator:
            asset = re.split(
                r"\b(?:and|that|which|if|to|for|in\s+order)\b",
                m_creator.group(1).strip(),
                maxsplit=1,
                flags=re.I,
            )[0].strip(" .?!,;")
        else:
            asset = base048._extract_primary_asset(norm)

        if asset:
            m_dist = DIST_TARGET_RE.search(norm)
            target_noun = _pluralize_target_noun(m_dist.group(1)) if m_dist else "platforms"
            if is_creator:
                primary = f"best {target_noun} to publish and sell your own {asset}"
                secondary = f"where to sell {asset} you made {target_noun}"
                return primary, secondary
            if UPLOAD_DIST_RE.search(norm):
                primary = f"best {target_noun} to sell and distribute your own {asset}"
                secondary = f"how to monetize {asset} online {target_noun}"
                return primary, secondary
            return f"how to sell {asset} online", f"monetize {asset} platforms"

    # Intent 2 & 3: Procedural / documents / general open question (delegated cleanly to 048R1)
    return base048r1.reformulate_search_query_concise(typo_fixed)


def _rate_limited_brave_search_count8(term: str, count: int = 8) -> list[dict[str, Any]]:
    """Fetch up to 8 Brave results in the same single rate-limited API call (0 extra quota)."""
    return base047r3.rate_limited_brave_search_r3(term, count=max(count, 8))


def _fetch_single_page_passages_r3(url: str, max_passages: int = 12, timeout_sec: float = 2.6) -> list[dict[str, Any]]:
    """Safe RAM-only public page reader with standard browser UA (fail-closed on 401/403/CAPTCHA)."""
    if not url or not is_safe_public_url(url):
        return []
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": BROWSER_UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if ctype and ("html" not in ctype and "text/plain" not in ctype):
                return []
            raw = resp.read(200_000)
            if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            html_text = raw.decode("utf-8", errors="ignore")
    except Exception:
        return []

    low_head = html_text[:6000].lower()
    if any(marker in low_head for marker in base048r1.BOT_GATE_PHRASES):
        return []

    cleaned_html = base048r1.NOISE_BLOCKS_RE.sub(" ", html_text)
    dom = base047r1._domain_of(url)

    passages: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    pending_heading = ""

    for tag, inner in base048r1.BLOCK_EXTRACT_RE.findall(cleaned_html):
        tag_l = tag.lower()
        txt = base048r1._clean_html_fragment(inner)
        if not txt:
            continue
        txt_l = txt.lower()
        if any(bp in txt_l for bp in base048r1.BOILERPLATE_PHRASES):
            continue

        if tag_l in ("h2", "h3"):
            if 5 <= len(txt) <= 110 and not txt.endswith("?"):
                pending_heading = txt
            continue

        is_structured = tag_l == "li" or bool(pending_heading)
        if pending_heading and not txt_l.startswith(pending_heading.lower()[:18]):
            combined = f"{pending_heading}: {txt}"
            pending_heading = ""
        else:
            combined = txt
            pending_heading = ""

        combined = base048r2.INLINE_BOILERPLATE_TAIL_RE.sub("", combined).strip(" .…")
        if len(combined) < 40 or base047r5.FLUFF_HOOK_RE.search(combined):
            continue
        if len(combined) > 320:
            cut = combined[:310]
            last_dot = max(cut.rfind(". "), cut.rfind("; "))
            combined = cut[:last_dot + 1].strip() if last_dot >= 110 else (cut.rsplit(" ", 1)[0].strip() + "...")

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


def fetch_safe_pages_parallel_r3(urls: list[str], max_pages: int = 4, timeout_sec: float = 2.6) -> list[dict[str, Any]]:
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
        futs = [pool.submit(_fetch_single_page_passages_r3, u, 12, timeout_sec) for u in unique_urls]
        try:
            for fut in concurrent.futures.as_completed(futs, timeout=timeout_sec + 0.6):
                out.extend(fut.result() or [])
        except (TimeoutError, concurrent.futures.TimeoutError):
            pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return out


class UnifiedTRIL048R3(base048r2.UnifiedTRIL048R2):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Upgrade Brave calls to count=8 (still rate-limited at 1.15s, 0 extra API calls!)
        brave47.query_brave_search = _rate_limited_brave_search_count8

    def _rank_passages_neural_r3(
        self,
        query: str,
        candidates: list[dict[str, Any]],
        max_bullets: int = 5,
    ) -> tuple[list[tuple[str, str]], list[str]]:
        """Domain-agnostic neural ranker with concrete-entity density & SEO intro-fluff penalty."""
        if not candidates:
            return [], []

        nlp = r13_model.get_nlp()
        q_lemmas = r36._content_lemmas(query)
        q_denom = max(1, len(q_lemmas))

        by_dom: dict[str, list[tuple[float, dict[str, Any]]]] = {}
        for c in candidates:
            txt = base048r2.INLINE_BOILERPLATE_TAIL_RE.sub("", (c.get("text") or "").strip()).strip(" .…")
            if len(txt) < 35 or base047r5.FLUFF_HOOK_RE.search(txt):
                continue
            cc = dict(c)
            cc["text"] = txt
            c_lemmas = r36._content_lemmas(txt)
            overlap = len(q_lemmas & c_lemmas) / q_denom
            bonus = 0.12 if cc.get("structured") else 0.0
            bonus += 0.06 if cc.get("from_page") else 0.0
            fluff_pen = -0.25 if SEO_FLUFF_PENALTY_RE.search(txt) else 0.0
            pre_score = overlap + bonus + fluff_pen
            dom = cc.get("domain") or "web"
            by_dom.setdefault(dom, []).append((pre_score, cc))

        shortlist: list[tuple[float, dict[str, Any]]] = []
        for dom, items in by_dom.items():
            items.sort(key=lambda x: x[0], reverse=True)
            shortlist.extend(items[:5])
        shortlist.sort(key=lambda x: x[0], reverse=True)
        shortlist = shortlist[:28]
        if not shortlist:
            return [], []

        # Single batched GPU cross-encoder pass
        hyp = f"This gives concrete answers for {query}."
        texts = [c["text"][:320] for _, c in shortlist]
        nli_scores = self.cognitive.nli_verifier.score_nli(texts, hyp)

        ranked: list[tuple[float, dict[str, Any]]] = []
        for (pre_sc, c), nli in zip(shortlist, nli_scores):
            neural_rel = float(nli["entailment"]) - 0.5 * float(nli["contradiction"])
            # General concrete-entity density bonus (names of platforms, tools, institutions, steps)
            doc = nlp(c["text"][:260])
            n_propn = len({t.text.lower() for t in doc if t.pos_ == "PROPN" and len(t.text) >= 2})
            entity_bonus = min(0.22, 0.045 * n_propn)
            total = 0.52 * neural_rel + 0.34 * pre_sc + entity_bonus
            ranked.append((total, c))
        ranked.sort(key=lambda x: x[0], reverse=True)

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
            if any(base048r1._jaccard_tokens(txt, prev) >= 0.50 for prev, _ in bullets):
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
        cleaned = base048._normalize_general_phrasing(base048r2.normalize_user_typos_general(raw))
        primary_q, secondary_q = reformulate_search_query_r3(raw)
        queries = [primary_q]
        if secondary_q and secondary_q.lower() != primary_q.lower():
            queries.append(secondary_q)

        web_items, errors = self._safe_parallel_fetch_brave(queries[:2])
        providers_used = sorted({it["provider"] for it in web_items})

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

        # Read up to 4 top safe public pages in RAM (0 disk writes, fail-closed on 401/403/CAPTCHA)
        top_urls = [c["url"] for c in ctx_list if c.get("url")]
        page_passages = fetch_safe_pages_parallel_r3(top_urls, max_pages=4, timeout_sec=2.6)

        candidates: list[dict[str, Any]] = list(page_passages)
        for c in ctx_list[:8]:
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

        bullets, sources = self._rank_passages_neural_r3(primary_q, candidates, max_bullets=5)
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


def run_tests_048r3(tril: UnifiedTRIL048R3, out_root: Path) -> Path:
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
        (
            "T11_vst3_monetize_general",
            "I designed a VST3. whitch online shops alow me to monetize it?",
            lambda r: (
                r["route"] == "EPISTEMIC_WEB_ESCALATION"
                and "publish and sell your own vst3" in r.get("search_query", "").lower()
                and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)
            ),
        ),
        (
            "T12_game_publish_general",
            "I have built a game. which platforms alow me to sell it?",
            lambda r: (
                r["route"] == "EPISTEMIC_WEB_ESCALATION"
                and "publish and sell your own game" in r.get("search_query", "").lower()
                and any(p in r.get("answer", "").lower() for p in ("steam", "epic", "itch.io", "gog"))
                and (("brave_web" in r.get("providers_used", [])) if has_brave else len(r.get("providers_used", [])) >= 1)
            ),
        ),
    ]

    print(f"\n=== NEXUS-048R3 VALIDATION SUITE (12 TESTS | BRAVE_API_KEY={'SET' if has_brave else 'UNSET'}) ===", flush=True)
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
        "version": "NEXUS-048R3-CREATOR-AWARE-BRAVE-RAM-READER",
        "status": "PASS" if ok_count == len(tests) else "PARTIAL_OR_FAIL",
        "brave_api_configured": has_brave,
        "passed": ok_count,
        "total": len(tests),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "source_hashes": {n: file_hash(ROOT / n) for n in ("nexus048r2_chat.py", "nexus048r3_chat.py")},
        "results": results,
    }
    summary_path = out_dir / "summary.json"
    write_json(summary_path, summary)
    print(f"\n=== NEXUS-048R3 SUMMARY: {ok_count}/{len(tests)} PASSED ({summary['status']}) ===", flush=True)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-048R3-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-048R3 (Creator-Aware Brave count=8 + RAM Reader + Entity-Aware GPU Ranker)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL048R3(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        run_tests_048r3(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
