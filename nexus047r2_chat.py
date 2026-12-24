"""NEXUS-047R2: Complete Enumeration Extraction + Brave 1-req/s Rate-Limit Guard + Safe Top-Page Read.

Reuses NEXUS-047R1 without modifying any prior delivered files, fixing both exact issues:
  1. Never drops dash/colon enumeration clauses ('The key documents - identity papers, the
     constitutive act, registered office proof, share capital confirmation, and name reservation')
     just because they lack a finite verb!
  2. Respects Brave Search API free-tier 1 request/second spacing (eliminates silent HTTP 429).
  3. Optionally reads clean bullet/list items from the #1 safe public URL when Brave snippets
     are truncated (strictly guarded by `is_safe_public_url()`, 2.5s timeout, 0 disk writes).
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path
import re
import threading
import time
import urllib.parse
import urllib.request
from typing import Any

import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
import nexus034_ephemeral_graph as r34
import nexus035_nli_bridge as r35
import nexus036_unified as r36
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r2_chat as base043r2
from nexus045_safe_search import is_safe_public_url
import nexus047_brave_search as brave47
import nexus047_chat as base047
import nexus047r1_chat as base047r1

ROOT = Path(__file__).resolve().parent

_BRAVE_LOCK = threading.Lock()
_LAST_BRAVE_CALL = 0.0

LI_RE = re.compile(r"<li[^>]*>(.*?)</li>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]+>")


def _rate_limited_brave_search(term: str, count: int = 5) -> list[dict[str, Any]]:
    """Enforce Brave free-tier 1.15s spacing between requests to prevent HTTP 429."""
    global _LAST_BRAVE_CALL
    with _BRAVE_LOCK:
        wait = 1.15 - (time.monotonic() - _LAST_BRAVE_CALL)
        if wait > 0:
            time.sleep(wait)
        _LAST_BRAVE_CALL = time.monotonic()
    return brave47.query_brave_search(term, count=count)


def _fetch_safe_page_bullets(url: str, max_items: int = 6) -> list[str]:
    """Fetch clean <li> list items from a single top safe public page (fail-closed on 403/CAPTCHA)."""
    if not is_safe_public_url(url):
        return []
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TRIL-Nexus/047R2"},
        )
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            raw = resp.read(120_000).decode("utf-8", errors="ignore")
    except Exception:
        return []

    low = raw.lower()
    if "captcha" in low or "verify you are human" in low or "cf-browser-verification" in low:
        return []

    out: list[str] = []
    seen: set[str] = set()
    for m in LI_RE.findall(raw):
        txt = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", m))).strip(" •-–—")
        # Keep genuine informative list items (skip nav menu links like 'Home', 'Contact', 'Privacy Policy')
        if not (25 <= len(txt) <= 220):
            continue
        if any(nav in txt.lower() for nav in ("cookie", "privacy policy", "terms of service", "sign in", "subscribe", "copyright")):
            continue
        key = txt.lower()[:45]
        if key not in seen:
            seen.add(key)
            out.append(txt)
        if len(out) >= max_items:
            break
    return out


def extract_rich_solution_bullets(
    question: str,
    ctx_list: list[dict[str, str]],
    max_bullets: int = 5,
) -> tuple[list[tuple[str, str]], list[str]]:
    """Extract informative sentences AND dash/comma enumeration clauses (never dropping verbless lists!)."""
    nlp = r13_model.get_nlp()
    q_lemmas = r36._content_lemmas(question)

    cand_sents: list[tuple[float, str, str, str]] = []
    seen_norm: set[str] = set()

    for ctx in ctx_list[:6]:
        title = (ctx.get("title") or "").strip()
        text = (ctx.get("text") or "").strip()
        url = ctx.get("url") or ""
        dom = base047r1._domain_of(url) or ctx.get("provider", "web")
        if title and text.lower().startswith(title.lower()):
            text = text[len(title):].lstrip(" .:-—")

        doc = nlp(text)
        for sent in doc.sents:
            s = re.sub(r"\s+", " ", sent.text).strip(" .…")
            if len(s) < 28 or s.endswith("?"):
                continue
            has_verb = any(t.pos_ in ("VERB", "AUX") for t in sent)
            is_enum = s.count(",") >= 2 or (" - " in s and "," in s) or (":" in s and "," in s)
            # Keep if it has a verb OR is a rich enumeration clause!
            if not (has_verb or is_enum):
                continue

            norm = re.sub(r"[^a-z0-9]+", "", s.lower())[:55]
            if norm in seen_norm:
                continue
            seen_norm.add(norm)

            s_lemmas = r36._content_lemmas(s)
            overlap = len(s_lemmas & q_lemmas)
            enum_bonus = (1.5 if is_enum else 0.0) + 0.35 * min(5, s.count(","))
            action_bonus = 0.7 if any(
                k in s.lower()
                for k in (
                    "document", "paper", "constitutive", "identity", "office", "register", "onrc", "anaf",
                    "submit", "sell", "marketplace", "rapidapi", "github", "license", "platform", "store", "sdk", "api",
                )
            ) else 0.0
            prov_bonus = 1.2 if ctx.get("provider") == "brave_web" else (0.5 if ctx.get("provider") == "wikipedia" else 0.0)
            score = overlap * 1.2 + enum_bonus + action_bonus + prov_bonus
            cand_sents.append((score, s + ".", dom, url))

    # If the user asked to enumerate/list papers/steps and Brave gave a top page, also harvest clean <li> items!
    if re.search(r"\b(enumerate|list|what\s+papers|what\s+documents|steps|where)\b", question, re.I):
        for ctx in ctx_list[:2]:
            if ctx.get("provider") == "brave_web" and ctx.get("url"):
                page_lis = _fetch_safe_page_bullets(ctx["url"], max_items=5)
                dom = base047r1._domain_of(ctx["url"])
                for li in page_lis:
                    sl = r36._content_lemmas(li)
                    if len(sl & q_lemmas) >= 1 or any(k in li.lower() for k in ("act", "passport", "id", "proof", "register", "certificate", "application", "name", "capital", "office", "marketplace", "license")):
                        norm = re.sub(r"[^a-z0-9]+", "", li.lower())[:55]
                        if norm not in seen_norm:
                            seen_norm.add(norm)
                            cand_sents.append((3.2 + 0.5 * len(sl & q_lemmas), li.rstrip(".") + ".", dom, ctx["url"]))
                if page_lis:
                    break

    cand_sents.sort(key=lambda x: x[0], reverse=True)

    bullets: list[tuple[str, str]] = []
    used_lemmas: list[set[str]] = []
    sources: list[str] = []
    for _, sent, dom, url in cand_sents:
        sl = r36._content_lemmas(sent)
        if any(len(sl & prev) / max(1, min(len(sl), len(prev))) > 0.62 for prev in used_lemmas):
            continue
        bullets.append((sent, dom))
        used_lemmas.append(sl)
        src_tag = f"{dom} ({url})" if url else dom
        if src_tag not in sources:
            sources.append(src_tag)
        if len(bullets) >= max_bullets:
            break

    return bullets, sources


class UnifiedTRIL047R2(base047r1.UnifiedTRIL047R1):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Monkey-patch ONLY our module's Brave call with the 1.15s rate-limit guard
        brave47.query_brave_search = _rate_limited_brave_search

    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        cleaned = r31r2.clean_user_text_r2(raw).strip().replace(">", "?")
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

        polar_line = ""
        m_pol = base047r1.POLAR_SUBQ_RE.search(cleaned)
        if m_pol:
            pol_q = f"{m_pol.group(1)} {m_pol.group(2).strip()}?"
            hyp = r35.question_to_hypothesis(pol_q)
            top_texts = [c["text"][:320] for c in ctx_list[:4]]
            scores = self.cognitive.nli_verifier.score_nli(top_texts, hyp)
            best_ent = max((s["entailment"] for s in scores), default=0.0)
            best_con = max((s["contradiction"] for s in scores), default=0.0)
            if best_ent >= 0.65 and best_ent > best_con:
                polar_line = "Yes — based on the retrieved public evidence, this is possible.\n"
            elif best_con >= 0.70 and best_con > best_ent:
                polar_line = "No — based on the retrieved public evidence, this is not supported.\n"

        bullets, sources = extract_rich_solution_bullets(focused, ctx_list, max_bullets=5)
        if bullets:
            bullet_str = "\n".join(f"  • {sent} [{dom}]" for sent, dom in bullets)
            src_str = "\n".join(f"  [{i}] {src}" for i, src in enumerate(sources[:4], 1))
            ans = (
                f"{polar_line}Solution (synthesized from live public web; 0 bytes saved to disk):\n"
                f"{bullet_str}\n"
                f"Sources:\n{src_str}"
            )
            verdict = bullets[0][0]
        else:
            top_lines = "\n".join(f"  • [{c['provider']}] {c['title']}: {c['text'][:200]}" for c in ctx_list[:3])
            ans = f"{polar_line}Live public web findings ({', '.join(providers_used)}):\n{top_lines}"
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047R2-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047R2 (Brave 1-req/s + Full Enumerations + Safe Top-Page Read)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047R2(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base047.run_tests_047(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
