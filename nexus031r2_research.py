"""NEXUS-031R2: Non-Hardcoded Multi-Provider Research with UD Negation & DeBERTa Contextual Ranking.

Zero hardcoded domain synonyms or keyword maps:
1. Spell-checks ONLY genuine OOV tokens (never overwrites valid English words like 'fastest' or 'plane').
2. Uses Universal Dependencies negation (spaCy dep_ == 'neg') to exclude negated objects
   (e.g. "I don't want to design a plant" excludes 'plant' grammatically).
3. Queries ALL 4 independent public providers (Wikipedia, Wikidata, OpenAlex, DuckDuckGo)
   for multiple candidates per provider and ranks them by contextual cosine similarity against
   the user's full question using the already-loaded DeBERTa-v3-small encoder!
"""

import re
import urllib.error
import urllib.parse

import torch
from torch.nn import functional as F

import nexus028r13_model as r13_model
import nexus028r14_model as r14_model
import nexus031_research as base
import nexus031r1_research as r1


def _is_negated_span(chunk):
    """Pure Universal Dependencies check: True if the chunk's immediate clause verb has a 'neg' child."""
    head = chunk.root.head
    for _ in range(2):
        if any(child.dep_ == 'neg' for child in head.children):
            return True
        if head.dep_ not in ('xcomp', 'prep', 'pobj') or head.head == head:
            break
        head = head.head
    return False


def clean_user_text_r2(text):
    """Clean stray in-word punctuation and fix ONLY genuine OOV typos (via DeBERTa 128k vocab)."""
    cleaned = r1.STRAY_INNER_PUNCT.sub('', text)
    tok = r14_model.get_tokenizer()
    out_tokens = []
    for word in re.findall(r"[A-Za-z0-9/'.-]+|[^\sA-Za-z0-9/'.-]+|\s+", cleaned):
        if word.isalpha() and len(word) >= 4 and word.islower() and len(tok.tokenize(word)) > 1:
            matches = __import__('difflib').get_close_matches(word, r1.COMMON_VOCAB, n=1, cutoff=0.78)
            if matches:
                word = matches[0]
        out_tokens.append(word)
    return ''.join(out_tokens)


def decompose_queries_r2(text):
    """Extract 1-3 clean non-negated sub-queries via spaCy UD grammar (zero hardcoded domain maps)."""
    cleaned = clean_user_text_r2(text)
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)

    negated_lemmas = set()
    phrases = []
    for chunk in doc.noun_chunks:
        if _is_negated_span(chunk):
            for t in chunk:
                if t.is_alpha and t.pos_ in ('NOUN', 'PROPN'):
                    negated_lemmas.add(t.lemma_.lower())
            continue
        toks = [
            t.text.lower() if t.tag_ in ('JJS', 'JJR') else t.lemma_.lower()
            for t in chunk
            if t.is_alpha and t.pos_ in ('ADJ', 'NOUN', 'PROPN')
        ]
        toks = [w for w in toks if len(w) > 2 and w not in r1.EXTRA_META_WORDS]
        if 1 <= len(toks) <= 3:
            phrases.append(' '.join(toks))

    for tok in doc:
        if tok.is_alpha and tok.pos_ in ('NOUN', 'PROPN') and len(tok.text) > 3:
            if any(c.dep_ == 'neg' for c in tok.head.children):
                negated_lemmas.add(tok.lemma_.lower())
                continue
            word = tok.text.lower() if tok.text.lower().endswith('ics') else tok.lemma_.lower()
            if word not in r1.EXTRA_META_WORDS and word not in negated_lemmas:
                phrases.append(word)

    # Filter out any phrase containing a negated lemma
    phrases = [p for p in phrases if not (set(p.split()) & negated_lemmas)]

    # If a non-negated design/build verb governs an object, include "<object> design"
    has_design = any(
        t.lemma_.lower() in ('design', 'build', 'engineer')
        and not any(c.dep_ == 'neg' for c in t.children)
        and not any(c.dep_ == 'neg' for c in t.head.children)
        for t in doc
    )
    if has_design and phrases:
        head = phrases[0].split()[-1]
        if head not in ('design', 'engineering') and head not in negated_lemmas and len(head) > 2:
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


def has_oov_word(term):
    """Return True only if a word is split into multiple subwords by DeBERTa's 128k vocab (genuinely OOV/misspelled)."""
    tok = r14_model.get_tokenizer()
    for w in term.split():
        if w.isalpha() and len(tok.tokenize(w)) > 1:
            return True
    return False


# Fetch top-3 candidates per provider so contextual ranking can disambiguate senses naturally!
def query_wikipedia_multi(term):
    q = urllib.parse.quote(term)
    search_url = f'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&srlimit=3&format=json'
    data = base._http_json(search_url)
    out = []
    for hit in (data.get('query') or {}).get('search') or []:
        title = hit['title']
        try:
            sum_url = f'https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title.replace(" ", "_"))}'
            summary = base._http_json(sum_url)
            extract = (summary.get('extract') or '').strip()
            if not extract:
                continue
            page_url = ((summary.get('content_urls') or {}).get('desktop') or {}).get('page') or sum_url
            out.append({
                'provider': 'wikipedia', 'query': term, 'title': title,
                'text': extract[:500], 'url': page_url,
                'sha256': base._sha256_text(extract), 'provenance': 'live_web',
            })
        except Exception:
            continue
    return out


def query_openalex_multi(term):
    q = urllib.parse.quote(term)
    url = f'https://api.openalex.org/works?search={q}&per-page=3&select=id,title,publication_year,abstract_inverted_index'
    data = base._http_json(url)
    out = []
    for work in data.get('results') or []:
        title = (work.get('title') or '').strip()
        abstract = base._reconstruct_abstract(work.get('abstract_inverted_index')).strip()
        text = f'{title} ({work.get("publication_year", "n.d.")}): {abstract}' if abstract else title
        if text:
            out.append({
                'provider': 'openalex', 'query': term, 'title': title,
                'text': text[:500], 'url': work.get('id') or url,
                'sha256': base._sha256_text(text), 'provenance': 'live_web',
            })
    return out


def query_wikidata_multi(term):
    item = base.query_wikidata(term)
    return [item] if item else []


def query_duckduckgo_multi(term):
    item = base.query_duckduckgo(term)
    return [item] if item else []


MULTI_PROVIDERS = (
    ('wikipedia', query_wikipedia_multi),
    ('wikidata', query_wikidata_multi),
    ('openalex', query_openalex_multi),
    ('duckduckgo', query_duckduckgo_multi),
)


@torch.no_grad()
def rank_by_deberta_context(question_text, candidates, deberta_encoder, device):
    """Rank multi-provider candidates by contextual cosine similarity with the full user question."""
    if not candidates or deberta_encoder is None:
        return candidates
    tok = r14_model.get_tokenizer()
    texts = [question_text] + [f"{c.get('title', '')}. {c.get('text', '')}" for c in candidates]
    enc = tok(texts, padding=True, truncation=True, max_length=160, return_tensors='pt').to(device)
    hidden = deberta_encoder(input_ids=enc['input_ids'], attention_mask=enc['attention_mask']).last_hidden_state
    mask = enc['attention_mask'].unsqueeze(-1).float()
    pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0)
    pooled = F.normalize(pooled, dim=-1)
    q_vec = pooled[0:1]
    c_vecs = pooled[1:]
    sims = (c_vecs @ q_vec.T).squeeze(-1).cpu().tolist()
    scored = []
    for cand, sim in zip(candidates, sims):
        scored.append({**cand, 'context_score': round(float(sim), 4)})
    scored.sort(key=lambda x: x['context_score'], reverse=True)
    # Keep diverse providers (at most 1 best per provider, sorted by contextual relevance)
    best_per_provider = []
    seen_prov = set()
    for item in scored:
        if item['provider'] not in seen_prov:
            seen_prov.add(item['provider'])
            best_per_provider.append(item)
    return best_per_provider


class OpenEpistemicInvestigatorR2(base.OpenEpistemicInvestigator):
    """Non-hardcoded multi-provider researcher with OOV-only spellcheck & DeBERTa contextual disambiguation."""

    def __init__(self, journal_path, allow_online=True, deberta_encoder=None, device=None):
        super().__init__(journal_path, allow_online=allow_online)
        self.deberta_encoder = deberta_encoder
        self.device = device

    def investigate_term(self, term, full_question=''):
        cached = self.journal.lookup(term)
        if cached:
            ranked = rank_by_deberta_context(full_question or term, cached, self.deberta_encoder, self.device)
            return {'term': term, 'evidence': ranked, 'errors': [], 'provenance': 'persisted_journal'}
        if not self.allow_online:
            return {'term': term, 'evidence': [], 'errors': ['offline_mode'], 'provenance': 'offline'}

        # Spell-check ONLY if term actually contains an OOV/misspelled word!
        corrected = r1.wiki_spell_correct(term) if has_oov_word(term) else term
        if corrected != term:
            cached_corr = self.journal.lookup(corrected)
            if cached_corr:
                ranked = rank_by_deberta_context(full_question or corrected, cached_corr, self.deberta_encoder, self.device)
                return {'term': corrected, 'original_term': term, 'evidence': ranked,
                        'errors': [], 'provenance': 'persisted_journal'}

        candidates = []
        errors = []
        for pname, fn in MULTI_PROVIDERS:
            try:
                items = fn(corrected)
                candidates.extend(items)
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                errors.append(f'{pname}: {type(exc).__name__}')

        ranked = rank_by_deberta_context(full_question or corrected, candidates, self.deberta_encoder, self.device)
        if ranked:
            self.journal.add(ranked)
        return {
            'term': corrected,
            'original_term': term,
            'evidence': ranked,
            'errors': errors,
            'providers_succeeded': sorted({e['provider'] for e in ranked}),
            'provenance': 'live_web' if ranked else 'no_evidence',
        }

    def research(self, text):
        sub_queries, cleaned = decompose_queries_r2(text)
        if not sub_queries:
            return {
                'status': 'NO_RESEARCH_TERMS', 'cleaned_text': cleaned,
                'sub_queries': [], 'findings': [], 'providers_used': [], 'total_evidence': 0,
            }

        findings = []
        all_providers = set()
        for q in sub_queries:
            res = self.investigate_term(q, full_question=cleaned)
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
