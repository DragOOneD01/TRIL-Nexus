"""NEXUS-045A: Safe Public 7-Provider Multi-Sense Ephemeral Web Search (Zero Disk Persistence).

Safe Public Web Policy (aligned with owner's exact requirement):
  - ALLOWS public HTTP/HTTPS resources (including public government/agency pages such as anaf.ro,
    public encyclopedias, structured knowledge graphs, dictionaries, and scholarly indexes).
  - STRICTLY BLOCKS non-public / private / restricted resources:
      * non-HTTP(S) schemes (file://, ftp://, etc.)
      * loopback, RFC1918 private, link-local, or internal hosts (localhost, 127.*, 10.*, 192.168.*, .local, .internal)
      * authentication / admin / private portal paths (/login, /signin, /admin, /account, /dashboard, /intranet)
      * never sends cookies/credentials and fails closed on HTTP 401/403/407.

7 Independent Public Providers queried in parallel strictly into RAM (0 bytes persisted):
  1. Wikipedia (top-3 search + REST summary)
  2. Wikidata (top-5 entities with descriptions — multi-sense disambiguation!)
  3. DuckDuckGo (AbstractText + RelatedTopics — multi-sense brands, companies, mythology!)
  4. Wiktionary (public Wikimedia definitions)
  5. OpenLibrary (Internet Archive books/subjects)
  6. OpenAlex (scholarly science & engineering)
  7. Crossref (scholarly publications)
"""
from __future__ import annotations

import concurrent.futures
import ipaddress
import re
import urllib.error
import urllib.parse
from typing import Any

import nexus031_research as r31_base
import nexus031r2_research as r31r2
import nexus044_chat as r44

PRIVATE_HOST_SUFFIXES = (".local", ".internal", ".lan", ".home", ".corp", ".intranet")
RESTRICTED_PATH_RE = re.compile(
    r"/(?:login|signin|sign-in|auth|oauth|admin|wp-admin|account|dashboard|intranet|private|internal|cgi-bin|cpanel)(?:/|$|\?)",
    re.I,
)


def is_safe_public_url(url: str) -> bool:
    """Allow public HTTP/HTTPS pages (including public .gov/.ro), strictly block non-public/private/auth URLs."""
    try:
        parsed = urllib.parse.urlparse(url.strip())
    except Exception:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower().strip(".")
    if not host or host == "localhost" or host.endswith(PRIVATE_HOST_SUFFIXES):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    except ValueError:
        pass
    if RESTRICTED_PATH_RE.search(parsed.path or ""):
        return False
    return True


def query_wikidata_multi5(term: str) -> list[dict[str, Any]]:
    """Fetch top-5 Wikidata entities with descriptions (captures brands, companies, deities, etc.)."""
    q = urllib.parse.quote(term)
    url = f"https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}&language=en&limit=5&format=json"
    data = r31_base._http_json(url, timeout=4.0)
    out: list[dict[str, Any]] = []
    for hit in data.get("search") or []:
        label = (hit.get("label") or "").strip()
        desc = (hit.get("description") or "").strip()
        concept_uri = hit.get("concepturi") or url
        if label and desc and is_safe_public_url(concept_uri):
            out.append({
                "provider": "wikidata",
                "query": term,
                "title": label,
                "text": f"{label} is {desc}.",
                "url": concept_uri,
                "provenance": "live_web",
            })
    return out


def query_duckduckgo_multisense(term: str) -> list[dict[str, Any]]:
    """Fetch DuckDuckGo AbstractText PLUS RelatedTopics (crucial for polysemous brands/terms like 'Fortuna')."""
    q = urllib.parse.quote(term)
    url = f"https://api.duckduckgo.com/?q={q}&format=json&no_html=1&skip_disambig=0"
    data = r31_base._http_json(url, timeout=4.0)
    out: list[dict[str, Any]] = []

    heading = (data.get("Heading") or term).strip()
    abstract = (data.get("AbstractText") or "").strip()
    abs_url = data.get("AbstractURL") or url
    if abstract and is_safe_public_url(abs_url):
        out.append({
            "provider": "duckduckgo",
            "query": term,
            "title": heading,
            "text": abstract[:480],
            "url": abs_url,
            "provenance": "live_web",
        })

    # Extract up to 5 RelatedTopics (including nested topic groups!)
    def _collect_topics(nodes):
        for node in nodes or []:
            if len(out) >= 6:
                return
            if isinstance(node, dict) and "Topics" in node:
                _collect_topics(node["Topics"])
            elif isinstance(node, dict) and node.get("Text"):
                t_url = node.get("FirstURL") or url
                t_txt = node["Text"].strip()
                if len(t_txt) >= 15 and is_safe_public_url(t_url):
                    out.append({
                        "provider": "duckduckgo",
                        "query": term,
                        "title": heading,
                        "text": t_txt[:360],
                        "url": t_url,
                        "provenance": "live_web",
                    })

    _collect_topics(data.get("RelatedTopics"))
    return out


def query_wiktionary_multi(term: str) -> list[dict[str, Any]]:
    """Public Wikimedia Wiktionary REST API (word definitions & senses)."""
    clean = term.strip().split()[0] if term.strip() else ""
    if not clean:
        return []
    url = f"https://en.wiktionary.org/api/rest_v1/page/definition/{urllib.parse.quote(clean)}"
    data = r31_base._http_json(url, timeout=4.0)
    out: list[dict[str, Any]] = []
    for entry in (data.get("en") or [])[:2]:
        pos = entry.get("partOfSpeech", "")
        for defn in (entry.get("definitions") or [])[:2]:
            raw = re.sub(r"<[^>]+>", "", defn.get("definition") or "").strip()
            if len(raw) >= 12:
                out.append({
                    "provider": "wiktionary",
                    "query": term,
                    "title": f"{clean} ({pos})" if pos else clean,
                    "text": f"{clean} ({pos}): {raw[:320]}",
                    "url": f"https://en.wiktionary.org/wiki/{urllib.parse.quote(clean)}",
                    "provenance": "live_web",
                })
    return out


def query_openlibrary_multi(term: str) -> list[dict[str, Any]]:
    """Public Internet Archive OpenLibrary search (books, history, cultural topics)."""
    q = urllib.parse.quote(term)
    url = f"https://openlibrary.org/search.json?q={q}&limit=2&fields=title,author_name,first_publish_year,key,subject"
    data = r31_base._http_json(url, timeout=4.0)
    out: list[dict[str, Any]] = []
    for doc in (data.get("docs") or [])[:2]:
        title = (doc.get("title") or "").strip()
        authors = ", ".join((doc.get("author_name") or [])[:2])
        subjects = ", ".join((doc.get("subject") or [])[:4])
        key = doc.get("key") or ""
        page_url = f"https://openlibrary.org{key}" if key.startswith("/") else "https://openlibrary.org/"
        if title and is_safe_public_url(page_url):
            desc = f"Book '{title}'" + (f" by {authors}" if authors else "") + (f" covers: {subjects}." if subjects else ".")
            out.append({
                "provider": "openlibrary",
                "query": term,
                "title": title[:120],
                "text": desc[:360],
                "url": page_url,
                "provenance": "live_web",
            })
    return out


SAFE_PROVIDERS_7 = [
    ("wikipedia", r31r2.query_wikipedia_multi),
    ("wikidata", query_wikidata_multi5),
    ("duckduckgo", query_duckduckgo_multisense),
    ("wiktionary", query_wiktionary_multi),
    ("openlibrary", query_openlibrary_multi),
    ("openalex", r31r2.query_openalex_multi),
    ("crossref", r44.query_crossref_multi),
]


def parallel_safe_search(queries: list[str], timeout_sec: float = 4.5) -> tuple[list[dict[str, Any]], list[str]]:
    """Query all 7 safe public providers in parallel strictly into RAM (0 disk writes)."""
    if not queries:
        return [], ["empty_queries"]

    tasks = [(q, pname, fn) for q in queries[:2] for pname, fn in SAFE_PROVIDERS_7]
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

    pool = concurrent.futures.ThreadPoolExecutor(max_workers=min(12, len(tasks)))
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
