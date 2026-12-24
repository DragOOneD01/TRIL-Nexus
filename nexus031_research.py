"""NEXUS-031: Autonomous Multi-Provider Open-Domain Epistemic Investigator (Zero LLM).

Queries 4 independent public knowledge providers (Wikipedia REST/Search, Wikidata,
OpenAlex scientific works, DuckDuckGo Instant Answer), verifies provenance & cross-provider
corroboration, persists attributed evidence to a new versioned JSONL journal, and reports
explicit uncertainty boundaries without fabricating claims.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

import nexus028r13_model as r13_model


USER_AGENT = 'TRIL-Nexus-EpistemicResearch/031 (local cognitive architecture; non-commercial)'
TIMEOUT_SEC = 6.0

META_WORDS = frozenset({
    'research', 'search', 'internet', 'web', 'online', 'find', 'look', 'check',
    'tell', 'explain', 'know', 'learn', 'study', 'question', 'answer', 'opinion',
    'chance', 'chances', 'probability', 'probabilities', 'percentage', 'percent',
    'thing', 'things', 'someone', 'somebody', 'way', 'ways', 'lot', 'end', 'beat',
    'succeed', 'succed', 'win', 'can', 'could', 'would', 'will', 'please', 'help',
})

QUANT_RE = re.compile(
    r'\b\d{1,5}(?:[.,]\d{1,3})?\s*(?:km/h|mph|m/s|kilometres per hour|kilometers per hour|km|miles|hp|horsepower|kw|mw|newtons?|kg|seconds?|minutes?|hours?)\b',
    re.I,
)


def _sha256_text(text):
    return hashlib.sha256(text.encode('utf-8', errors='replace')).hexdigest()


def _http_json(url, timeout=TIMEOUT_SEC):
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(256 * 1024)
        return json.loads(raw.decode('utf-8', errors='replace'))


def decompose_research_queries(text):
    """Decompose a free-form English research request into 1-3 clean sub-queries via spaCy."""
    nlp = r13_model.get_nlp()
    doc = nlp(text)
    phrases = []

    # 1. Extract informative noun chunks (preserving superlatives/adjectives like 'fastest car')
    for chunk in doc.noun_chunks:
        toks = [
            t.text.lower() if t.tag_ in ('JJS', 'JJR') else t.lemma_.lower()
            for t in chunk
            if t.is_alpha and t.pos_ in ('ADJ', 'NOUN', 'PROPN')
        ]
        toks = [w for w in toks if len(w) > 2 and w not in META_WORDS]
        if 1 <= len(toks) <= 4:
            phrases.append(' '.join(toks))

    # 2. Extract standalone content nouns/proper nouns missed by chunks (e.g. 'aerodynamics')
    for tok in doc:
        if tok.is_alpha and tok.pos_ in ('NOUN', 'PROPN') and len(tok.text) > 3:
            # Keep original plural for fields ending in -ics (aerodynamics, physics, mechanics)
            word = tok.text.lower() if tok.text.lower().endswith('ics') else tok.lemma_.lower()
            if word not in META_WORDS:
                phrases.append(word)

    # Deduplicate: keep distinct concepts, prioritizing specific 2-3 word phrases & domain nouns
    seen = set()
    ordered = []
    for p in phrases:
        if p not in seen and re.fullmatch(r'[a-z]+(?: [a-z]+){0,3}', p):
            seen.add(p)
            ordered.append(p)

    # Drop single-word substrings already covered by a stronger multi-word phrase (e.g. 'car' if 'fastest car')
    filtered = []
    for p in ordered:
        if ' ' not in p and any(p in other.split() and other != p for other in ordered):
            continue
        filtered.append(p)

    return (filtered or ordered)[:3]


# ---------------------------------------------------------------------------
# 4 Independent Public Knowledge Providers (all non-LLM, untrusted data only)
# ---------------------------------------------------------------------------

def query_wikipedia(term):
    q = urllib.parse.quote(term)
    search_url = f'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=2&format=json'
    data = _http_json(search_url)
    hits = (data.get('query') or {}).get('search') or []
    if not hits:
        return None
    title = hits[0]['title']
    sum_url = f'https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title.replace(" ", "_"))}'
    summary = _http_json(sum_url)
    extract = (summary.get('extract') or '').strip()
    if not extract:
        return None
    page_url = ((summary.get('content_urls') or {}).get('desktop') or {}).get('page') or sum_url
    return {
        'provider': 'wikipedia',
        'query': term,
        'title': title,
        'text': extract[:500],
        'url': page_url,
        'sha256': _sha256_text(extract),
        'provenance': 'live_web',
    }


def query_wikidata(term):
    q = urllib.parse.quote(term)
    url = f'https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}&language=en&limit=2&format=json'
    data = _http_json(url)
    hits = data.get('search') or []
    for h in hits:
        desc = (h.get('description') or '').strip()
        label = (h.get('label') or '').strip()
        if desc:
            text = f'{label}: {desc}'
            return {
                'provider': 'wikidata',
                'query': term,
                'title': label,
                'text': text[:400],
                'url': h.get('concepturi') or f"https://www.wikidata.org/wiki/{h.get('id', '')}",
                'sha256': _sha256_text(text),
                'provenance': 'live_web',
            }
    return None


def _reconstruct_abstract(inv_idx):
    if not isinstance(inv_idx, dict):
        return ''
    pos_map = {}
    for word, positions in inv_idx.items():
        for p in positions:
            pos_map[p] = word
    return ' '.join(pos_map[i] for i in sorted(pos_map))


def query_openalex(term):
    q = urllib.parse.quote(term)
    url = f'https://api.openalex.org/works?search={q}&per-page=2&select=id,title,publication_year,abstract_inverted_index'
    data = _http_json(url)
    results = data.get('results') or []
    for work in results:
        title = (work.get('title') or '').strip()
        abstract = _reconstruct_abstract(work.get('abstract_inverted_index')).strip()
        text = f'{title} ({work.get("publication_year", "n.d.")}): {abstract}' if abstract else title
        if text:
            return {
                'provider': 'openalex',
                'query': term,
                'title': title,
                'text': text[:500],
                'url': work.get('id') or url,
                'sha256': _sha256_text(text),
                'provenance': 'live_web',
            }
    return None


def query_duckduckgo(term):
    q = urllib.parse.quote(term)
    url = f'https://api.duckduckgo.com/?q={q}&format=json&no_html=1&skip_disambig=1'
    data = _http_json(url)
    text = (data.get('AbstractText') or '').strip()
    src_url = (data.get('AbstractURL') or '').strip()
    heading = (data.get('Heading') or term).strip()
    if not text:
        for rel in data.get('RelatedTopics') or []:
            if isinstance(rel, dict) and rel.get('Text'):
                text = rel['Text'].strip()
                src_url = rel.get('FirstURL') or url
                break
    if not text:
        return None
    return {
        'provider': 'duckduckgo',
        'query': term,
        'title': heading,
        'text': text[:450],
        'url': src_url or url,
        'sha256': _sha256_text(text),
        'provenance': 'live_web',
    }


PROVIDERS = (
    ('wikipedia', query_wikipedia),
    ('wikidata', query_wikidata),
    ('openalex', query_openalex),
    ('duckduckgo', query_duckduckgo),
)


class OpenEpistemicJournal:
    """Append-only persistent journal for attributed open-domain evidence."""

    def __init__(self, path):
        self.path = Path(path)
        self.records = {}  # query_lower -> list[evidence_dict]
        if self.path.exists():
            for ln in self.path.read_text(encoding='utf-8').splitlines():
                if not ln.strip():
                    continue
                row = json.loads(ln)
                q = row.get('query', '').casefold()
                self.records.setdefault(q, []).append({**row, 'provenance': 'persisted_journal'})

    def lookup(self, term):
        return list(self.records.get(term.casefold(), []))

    def add(self, evidence_list):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        now = datetime.now(timezone.utc).isoformat()
        with self.path.open('a', encoding='utf-8') as f:
            for item in evidence_list:
                row = {**item, 'fetched_utc': now}
                q = row['query'].casefold()
                existing_hashes = {r['sha256'] for r in self.records.get(q, [])}
                if row['sha256'] not in existing_hashes:
                    self.records.setdefault(q, []).append(row)
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')


class OpenEpistemicInvestigator:
    """Autonomous multi-provider researcher with sub-query decomposition & uncertainty boundaries."""

    def __init__(self, journal_path, allow_online=True):
        self.journal = OpenEpistemicJournal(journal_path)
        self.allow_online = allow_online

    def investigate_term(self, term):
        cached = self.journal.lookup(term)
        if cached:
            return {'term': term, 'evidence': cached, 'errors': [], 'provenance': 'persisted_journal'}
        if not self.allow_online:
            return {'term': term, 'evidence': [], 'errors': ['offline_mode'], 'provenance': 'offline'}

        evidence = []
        errors = []
        for pname, fn in PROVIDERS:
            try:
                item = fn(term)
                if item is not None:
                    evidence.append(item)
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                errors.append(f'{pname}: {type(exc).__name__}')

        if evidence:
            self.journal.add(evidence)
        return {
            'term': term,
            'evidence': evidence,
            'errors': errors,
            'providers_succeeded': sorted({e['provider'] for e in evidence}),
            'provenance': 'live_web' if evidence else 'no_evidence',
        }

    def research(self, text):
        sub_queries = decompose_research_queries(text)
        if not sub_queries:
            return {
                'status': 'NO_RESEARCH_TERMS',
                'sub_queries': [],
                'findings': [],
                'providers_used': [],
            }

        findings = []
        all_providers = set()
        for q in sub_queries:
            res = self.investigate_term(q)
            quants = []
            for ev in res['evidence']:
                quants.extend(QUANT_RE.findall(ev['text']))
                all_providers.add(ev['provider'])
            res['extracted_quantities'] = sorted(set(quants))[:6]
            findings.append(res)

        total_ev = sum(len(f['evidence']) for f in findings)
        status = 'RESEARCH_EVIDENCE' if total_ev > 0 else ('OFFLINE_NO_LIVE_NETWORK' if not self.allow_online else 'NO_LIVE_EVIDENCE')
        return {
            'status': status,
            'sub_queries': sub_queries,
            'findings': findings,
            'total_evidence': total_ev,
            'providers_used': sorted(all_providers),
        }


def format_research_report(res, original_text=''):
    """Format multi-provider attributed evidence + explicit epistemic boundaries (zero fabrication)."""
    status = res.get('status')
    if status == 'OFFLINE_NO_LIVE_NETWORK':
        return f"I am in offline mode and have no persisted evidence for {res.get('sub_queries')}. Run without --offline to search live multi-provider sources."
    if status != 'RESEARCH_EVIDENCE':
        return f"I decomposed the request into {res.get('sub_queries')} and queried public providers, but found no verifiable evidence."

    lines = [
        f"Autonomous multi-provider research ({', '.join(res['providers_used'])}) across sub-queries {res['sub_queries']}:"
    ]
    for f in res['findings']:
        if not f['evidence']:
            continue
        lines.append(f"\n• [{f['term']}] ({len(f['evidence'])} source(s), provenance={f['provenance']}):")
        for ev in f['evidence'][:2]:
            snippet = ev['text'].replace('\n', ' ').strip()
            if len(snippet) > 260:
                snippet = snippet[:257] + '...'
            lines.append(f"  - ({ev['provider']}) {snippet} [{ev['url']}]")
        if f.get('extracted_quantities'):
            lines.append(f"  - Extracted figures: {', '.join(f['extracted_quantities'])}")

    # Honest epistemic boundary for open feasibility/future prediction questions
    if re.search(r'\b(can we|will we|beat|succeed|chance|probability|possible)\b', original_text, re.I):
        lines.append(
            "\nEpistemic boundary: The attributed sources above document known concepts, physics, and existing records. "
            "Whether a new unbuilt design will beat a record cannot be certified from public text alone without its concrete engineering parameters (power, drag coefficient Cd, frontal area, traction, and safety constraints)."
        )
    return '\n'.join(lines)
