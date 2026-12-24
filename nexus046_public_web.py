"""NEXUS-046A: Safe 8-Provider Public Web Search (Real Public Web Results + Reference APIs).

Adds real public web search results (`duckduckgo_web`) alongside the 7 safe reference providers
(`wikipedia`, `wikidata`, `duckduckgo`, `wiktionary`, `openlibrary`, `openalex`, `crossref`).
Strictly enforces `is_safe_public_url()` (allows public .gov/.ro/.eu like onrc.ro & anaf.ro;
strictly blocks private/local/auth/admin URLs; fails closed on HTTP 401/403/CAPTCHA; 0 disk writes).
"""
from __future__ import annotations

import concurrent.futures
import html
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from nexus045_safe_search import SAFE_PROVIDERS_7, is_safe_public_url

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TRIL-Nexus-PublicSearch/046"

DDG_RESULT_LINK_RE = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
    re.I | re.S,
)
DDG_SNIPPET_RE = re.compile(
    r'<a[^>]+class="result__snippet"[^>]*>(.*?)</a>|<div[^>]+class="result__snippet"[^>]*>(.*?)</div>',
    re.I | re.S,
)
TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", raw))).strip()


def _unwrap_ddg_url(href: str) -> str:
    if "uddg=" in href:
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        if qs.get("uddg"):
            return qs["uddg"][0]
    if href.startswith("//"):
        return "https:" + href
    return href


def query_duckduckgo_web_public(term: str) -> list[dict[str, Any]]:
    """Fetch public web search snippets from DuckDuckGo HTML (fail-closed on any bot-check/403)."""
    q = urllib.parse.quote_plus(term)
    url = f"https://html.duckduckgo.com/html/?q={q}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9,ro;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=4.5) as resp:
        page = resp.read(200_000).decode("utf-8", errors="ignore")

    # Fail closed if an anti-bot / CAPTCHA gate is returned (never attempt to bypass)
    low_p = page.lower()
    if "anomaly-modal" in low_p or "captcha" in low_p or "verify you are human" in low_p:
        return []

    links = DDG_RESULT_LINK_RE.findall(page)
    snippets = DDG_SNIPPET_RE.findall(page)
    out: list[dict[str, Any]] = []
    for idx, (href, raw_title) in enumerate(links[:5]):
        real_url = _unwrap_ddg_url(href)
        if not is_safe_public_url(real_url):
            continue
        title = _strip_html(raw_title)
        snip = ""
        if idx < len(snippets):
            snip = _strip_html(snippets[idx][0] or snippets[idx][1])
        text = f"{title}. {snip}".strip() if snip else title
        if len(text) >= 20:
            out.append({
                "provider": "web_search",
                "query": term,
                "title": title[:120],
                "text": text[:420],
                "url": real_url,
                "provenance": "live_web",
            })
    return out


SAFE_PROVIDERS_8 = [("web_search", query_duckduckgo_web_public)] + list(SAFE_PROVIDERS_7)


def parallel_safe_search_8(queries: list[str], timeout_sec: float = 5.5) -> tuple[list[dict[str, Any]], list[str]]:
    """Query all 8 safe public providers in parallel strictly into RAM (0 disk bytes)."""
    if not queries:
        return [], ["empty_queries"]

    tasks = [(q, pname, fn) for q in queries[:2] for pname, fn in SAFE_PROVIDERS_8]
    items: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_keys: set[str] = set()

    def _call(q: str, pname: str, fn):
        try:
            res = fn(q)
            safe_res = [it for it in res if is_safe_public_url(it.get("url") or "https://example.org/")]
            return pname, safe_res, None
        except (urllib.error.URLError, TimeoutError, concurrent.futures.TimeoutError, OSError, ValueError, KeyError) as exc:
            return pname, [], f"{pname}: {type(exc).__name__}"

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=min(14, len(tasks)))
    try:
        futs = [pool.submit(_call, q, pname, fn) for q, pname, fn in tasks]
        try:
            for fut in concurrent.futures.as_completed(futs, timeout=timeout_sec):
                pname, res, err = fut.result()
                if err:
                    errors.append(err)
                for it in res:
                    uid = f"{it.get('provider')}:{it.get('title')}:{it.get('text', '')[:60]}"
                    if uid not in seen_keys:
                        seen_keys.add(uid)
                        items.append(it)
        except (TimeoutError, concurrent.futures.TimeoutError):
            errors.append(f"global_timeout_{timeout_sec}s")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    return items, errors
