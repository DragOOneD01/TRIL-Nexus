"""NEXUS-031R1: Typo-resilient, relevance-filtered Multi-Provider Open-Domain Researcher.

Upgrades NEXUS-031 without modifying any prior version:
1. Pre-cleans stray adjacent-key punctuation inside words (e.g. 'p[recious' -> 'precious')
   and normalizes common typos via difflib + Wikipedia's native searchinfo.suggestion.
2. Filters out generic filler queries ('world', 'competence', etc.) and composes cleaner
   domain sub-queries (e.g. 'fastest plane', 'plane design').
3. Enforces strict lexical relevance filtering on every provider snippet so off-topic
   papers (e.g. medical anesthesia for 'fastest plane') are rejected.
4. Supports numbered bullet extraction from attributed multi-source findings for follow-up
   enumeration requests.
"""

import difflib
import json
import re
import urllib.error
import urllib.parse

import nexus028r13_model as r13_model
import nexus031_research as base


# Clean stray adjacent-key brackets/symbols glued inside alphabetic words (e.g. p[recious)
STRAY_INNER_PUNCT = re.compile(r'(?<=[A-Za-z])[\[\]{};\\`](?=[A-Za-z])')

COMMON_VOCAB = frozenset({
    'fastest', 'slowest', 'aerodynamics', 'aerodynamic', 'aircraft', 'airplane', 'plane',
    'planes', 'design', 'engineering', 'aerospace', 'propulsion', 'materials', 'structures',
    'competence', 'competences', 'skills', 'previous', 'question', 'enumerate', 'difference',
    'kilometres', 'kilometers', 'minutes', 'hours', 'speed', 'velocity', 'through', 'because',
    'survive', 'destroy', 'probability', 'probabilities', 'succeed', 'world', 'research',
    'internet', 'car', 'cars', 'train', 'trains', 'leopard', 'cheetah', 'cheetahs', 'human',
    'humans', 'distance', 'duration', 'average', 'steady', 'constant', 'destination',
    'departing', 'arrival', 'between', 'together', 'separate', 'missing', 'unknown',
})

EXTRA_META_WORDS = base.META_WORDS | frozenset({
    'world', 'competence', 'competences', 'skill', 'skills', 'need', 'want', 'require',
    'consideration', 'previous', 'precious', 'enumerate', 'list', 'summarize', 'detail',
    'taking', 'into', 'account', 'about', 'regarding', 'make', 'build', 'create',
})

FOLLOWUP_RE = re.compile(
    r'\b(enumerate|list|bullet|summarize|elaborate|previous|precious|them|those|above|earlier)\b',
    re.I,
)


def clean_user_text(text):
    """Normalize stray in-word punctuation and obvious typos without altering numbers/proper names."""
    cleaned = STRAY_INNER_PUNCT.sub('', text)
    nlp = r13_model.get_nlp()
    vocab = nlp.vocab
    out_tokens = []
    for tok in re.findall(r"[A-Za-z0-9/'.-]+|[^\sA-Za-z0-9/'.-]+|\s+", cleaned):
        if tok.isalpha() and len(tok) >= 4 and tok.islower():
            # Keep if recognized as a normal English word in spaCy's lexeme table with non-OOV flag
            lex = vocab[tok]
            if lex.is_oov:
                matches = difflib.get_close_matches(tok, COMMON_VOCAB, n=1, cutoff=0.78)
                if matches:
                    tok = matches[0]
        out_tokens.append(tok)
    return ''.join(out_tokens)


def decompose_queries_r1(text):
    """Extract 1-3 clean, typo-corrected domain sub-queries, avoiding generic filler nouns."""
    cleaned = clean_user_text(text)
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)
    phrases = []

    for chunk in doc.noun_chunks:
        toks = [
            t.text.lower() if t.tag_ in ('JJS', 'JJR') else t.lemma_.lower()
            for t in chunk
            if t.is_alpha and t.pos_ in ('ADJ', 'NOUN', 'PROPN')
        ]
        toks = [w for w in toks if len(w) > 2 and w not in EXTRA_META_WORDS]
        if 1 <= len(toks) <= 3:
            phrases.append(' '.join(toks))

    for tok in doc:
        if tok.is_alpha and tok.pos_ in ('NOUN', 'PROPN') and len(tok.text) > 3:
            word = tok.text.lower() if tok.text.lower().endswith('ics') else tok.lemma_.lower()
            if word not in EXTRA_META_WORDS:
                phrases.append(word)

    # If user asks about designing/building a specific object (e.g. 'design ... plane'), add '<object> design'
    has_design = any(t.lemma_.lower() in ('design', 'build', 'engineer') for t in doc)
    if has_design and phrases:
        head = phrases[0].split()[-1]
        if head not in ('design', 'engineering') and len(head) > 2:
            phrases.append(f'{head} design')

    seen = set()
    ordered = []
    for p in phrases:
        if p not in seen and re.fullmatch(r'[a-z]+(?: [a-z]+){0,3}', p):
            seen.add(p)
            ordered.append(p)

    filtered = []
    for p in ordered:
        if ' ' not in p and any(p in other.split() and other != p for other in ordered):
            continue
        filtered.append(p)
    return (filtered or ordered)[:3], cleaned


def wiki_spell_correct(term):
    """Use Wikipedia's native searchinfo.suggestion to correct remaining typos online."""
    try:
        q = urllib.parse.quote(term)
        url = f'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srinfo=suggestion&srlimit=1&format=json'
        data = base._http_json(url)
        sugg = ((data.get('query') or {}).get('searchinfo') or {}).get('suggestion')
        if isinstance(sugg, str) and sugg.strip() and sugg.strip().lower() != term.lower():
            return sugg.strip().lower()
    except Exception:
        pass
    return term


def is_relevant(query, item):
    """Strict lexical relevance filter: snippet/title must share at least one content stem with query."""
    q_words = [w for w in re.findall(r'[a-z]{4,}', query.lower()) if w not in EXTRA_META_WORDS]
    if not q_words:
        return True
    haystack = (item.get('title', '') + ' ' + item.get('text', '')).lower()
    for w in q_words:
        stem = w[:-1] if len(w) > 5 and w.endswith('s') else w
        if stem in haystack:
            return True
    # Also accept direct domain synonyms for common aviation/vehicle queries
    syn_map = {
        'plane': ('aircraft', 'aviation', 'aerospace', 'flight', 'jet'),
        'car': ('automobile', 'vehicle', 'automotive', 'land speed'),
        'aerodynamic': ('aerodynamics', 'airflow', 'drag', 'lift'),
    }
    for w in q_words:
        for syn in syn_map.get(w, ()):
            if syn in haystack:
                return True
    return False


class OpenEpistemicInvestigatorR1(base.OpenEpistemicInvestigator):
    """Typo-resilient, relevance-filtered multi-provider investigator."""

    def investigate_term(self, term):
        cached = self.journal.lookup(term)
        if cached:
            return {'term': term, 'evidence': cached, 'errors': [], 'provenance': 'persisted_journal'}
        if not self.allow_online:
            return {'term': term, 'evidence': [], 'errors': ['offline_mode'], 'provenance': 'offline'}

        corrected = wiki_spell_correct(term)
        if corrected != term:
            cached_corr = self.journal.lookup(corrected)
            if cached_corr:
                return {'term': corrected, 'original_term': term, 'evidence': cached_corr,
                        'errors': [], 'provenance': 'persisted_journal'}

        evidence = []
        errors = []
        rejected = 0
        for pname, fn in base.PROVIDERS:
            try:
                item = fn(corrected)
                if item is not None:
                    if is_relevant(corrected, item):
                        evidence.append(item)
                    else:
                        rejected += 1
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                errors.append(f'{pname}: {type(exc).__name__}')

        if evidence:
            self.journal.add(evidence)
        return {
            'term': corrected,
            'original_term': term,
            'evidence': evidence,
            'rejected_offtopic': rejected,
            'errors': errors,
            'providers_succeeded': sorted({e['provider'] for e in evidence}),
            'provenance': 'live_web' if evidence else 'no_evidence',
        }

    def research(self, text):
        sub_queries, cleaned = decompose_queries_r1(text)
        if not sub_queries:
            return {
                'status': 'NO_RESEARCH_TERMS', 'cleaned_text': cleaned,
                'sub_queries': [], 'findings': [], 'providers_used': [], 'total_evidence': 0,
            }

        findings = []
        all_providers = set()
        for q in sub_queries:
            res = self.investigate_term(q)
            quants = []
            for ev in res['evidence']:
                quants.extend(base.QUANT_RE.findall(ev['text']))
                all_providers.add(ev['provider'])
            res['extracted_quantities'] = sorted(set(quants))[:6]
            findings.append(res)

        total_ev = sum(len(f['evidence']) for f in findings)
        status = 'RESEARCH_EVIDENCE' if total_ev > 0 else ('OFFLINE_NO_LIVE_NETWORK' if not self.allow_online else 'NO_LIVE_EVIDENCE')
        return {
            'status': status,
            'cleaned_text': cleaned,
            'sub_queries': [f['term'] for f in findings],
            'findings': findings,
            'total_evidence': total_ev,
            'providers_used': sorted(all_providers),
        }


def enumerate_from_research(last_research):
    """Extract clean numbered points from previously gathered attributed evidence (zero fabrication)."""
    bullets = []
    seen = set()
    for f in last_research.get('findings', []):
        for ev in f.get('evidence', []):
            # Split into sentences and keep informative factual sentences
            sents = re.split(r'(?<=[.!?])\s+', ev['text'].strip())
            for sent in sents:
                s = sent.strip()
                if len(s) >= 25 and s.lower() not in seen:
                    seen.add(s.lower())
                    bullets.append(f"{s} [{ev['provider']}: {ev['url']}]")
                    if len(bullets) >= 6:
                        break
            if len(bullets) >= 6:
                break
    if not bullets:
        return 'I do not have enough attributed points from the previous research turn to enumerate.'
    header = f"Enumerated points from attributed sources on {last_research.get('sub_queries', [])}:"
    body = '\n'.join(f'{i + 1}. {b}' for i, b in enumerate(bullets))
    return f'{header}\n{body}'
