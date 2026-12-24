"""NEXUS-047A: Official Brave Search API + 7 Safe Reference Providers (Zero Disk Persistence).

Reads the Brave Search API key strictly from environment variable `BRAVE_API_KEY` (never hardcoded).
Every returned URL is validated by `is_safe_public_url()` (allows public .gov/.ro/.eu like onrc.ro
and anaf.ro; strictly blocks private/local/login/admin URLs; 0 internet bytes saved to disk).
"""
from __future__ import annotations

import concurrent.futures
import gzip
import html
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from nexus045_safe_search import SAFE_PROVIDERS_7, is_safe_public_url

TAG_RE = re.compile(r"<[^>]+>")


def _clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", s or ""))).strip()


def query_brave_search(term: str, count: int = 5) -> list[dict[str, Any]]:
    """Query official Brave Web Search API using `BRAVE_API_KEY` env var (fail-closed if unset)."""
    api_key = os.environ.get("BRAVE_API_KEY", "").strip()
    if not api_key:
        return []

    q = urllib.parse.quote_plus(term.strip())
    url = f"https://api.search.brave.com/res/v1/web/search?q={q}&count={count}"
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": api_key,
            "User-Agent": "TRIL-Nexus-BraveSearch/047",
        },
    )
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        raw = resp.read(512 * 1024)
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        data = json.loads(raw.decode("utf-8", errors="replace"))

    out: list[dict[str, Any]] = []
    for item in (data.get("web") or {}).get("results") or []:
        res_url = (item.get("url") or "").strip()
        if not res_url or not is_safe_public_url(res_url):
            continue
        title = _clean_text(item.get("title") or "")
        desc = _clean_text(item.get("description") or "")
        extra = " ".join(_clean_text(s) for s in (item.get("extra_snippets") or [])[:2])
        body = " ".join(p for p in (desc, extra) if p).strip()
        text = f"{title}. {body}".strip() if body else title
        if len(text) >= 20:
            out.append({
                "provider": "brave_web",
                "query": term,
                "title": title[:140],
                "text": text[:520],
                "url": res_url,
                "provenance": "live_web",
            })
    return out


SAFE_PROVIDERS_8_BRAVE = [("brave_web", query_brave_search)] + list(SAFE_PROVIDERS_7)


def parallel_safe_search_brave(queries: list[str], timeout_sec: float = 5.5) -> tuple[list[dict[str, Any]], list[str]]:
    """Query Brave Web Search API + 7 safe public reference providers in parallel strictly into RAM."""
    if not queries:
        return [], ["empty_queries"]

    # Send ONLY the cleanest primary query to Brave (conserves free-tier quota!) + up to 2 queries to free APIs
    tasks: list[tuple[str, str, Any]] = []
    if os.environ.get("BRAVE_API_KEY", "").strip():
        tasks.append((queries[0], "brave_web", query_brave_search))
    for q in queries[:2]:
        for pname, fn in SAFE_PROVIDERS_7:
            tasks.append((q, pname, fn))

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
