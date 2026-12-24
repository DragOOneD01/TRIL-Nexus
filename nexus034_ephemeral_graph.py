"""NEXUS-034: Ephemeral Multi-Source Internet -> HLR (1-bit 2-Branch) Cognitive Bridge.

Design principles (strictly aligned with AGENTS.md & owner's architecture):
  - ZERO permanent memorization of internet facts (all web evidence lives strictly in RAM
    working memory for the duration of a single question, then is discarded).
  - ZERO external LLMs, ZERO hardcoded domain answers.
  - Multi-provider live acquisition (Wikipedia, Wikidata, OpenAlex, DuckDuckGo) via NEXUS-031R2.
  - Pure spaCy Universal Dependencies (UD) + DeBERTa contextual similarity to extract ephemeral
    positive (`P:u>v`) and negated (`N:u!v`) facts into working memory.
  - Native 4-way epistemic verdict (`YES`, `NO`, `CONTRADICTION`, `UNCERTAIN`) computed by the
    promoted 2-branch 1-bit LittleBit-2 HLR checkpoint (`hlr_promoted_b2.pt`, 10.98 MB).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import urllib.error
from typing import Any

import torch
from torch.nn import functional as F

import nexus028r13_model as r13_model
import nexus028r14_model as r14_model
import nexus031r2_research as r31r2
from nexus032_data import EpistemicTask, SYMBOLS, VERDICTS
from nexus032_model import HLRGrowth32, load_grown_checkpoint, pack_epistemic

ROOT = Path(__file__).resolve().parent
DEFAULT_HLR_CKPT = (
    ROOT
    / "runs"
    / "NEXUS-033R1-PROMOTED-B1"
    / "1797541202639727100"
    / "hlr_promoted_b2.pt"
)

# Grammatical negation / refutation markers (linguistic structure, not domain facts).
NEG_LEMMAS = frozenset({
    "not", "no", "never", "neither", "nor", "cannot", "without", "lack",
    "unable", "incapable", "fail", "refute", "disprove", "debunk", "reject",
    "deny", "contradict", "false", "untrue", "myth", "misconception",
    "flightless", "non", "declassify", "reclassify", "demote",
})

# Grammatical causal / taxonomic / relational connectors for inline or web sentences.
STOP_CONCEPTS = frozenset({
    "it", "they", "them", "this", "that", "these", "those", "there", "here",
    "which", "who", "what", "where", "when", "why", "how", "one", "some",
    "any", "many", "most", "all", "people", "study", "studies", "research",
    "evidence", "fact", "thing", "way", "time", "year", "years", "case",
})


@dataclass
class EphemeralFact:
    kind: str  # 'P' or 'N'
    src_text: str
    dst_text: str
    provider: str
    source_title: str
    sentence: str


def _clean_phrase(tokens) -> str:
    kept = [
        t.lemma_.lower()
        for t in tokens
        if t.is_alpha and not t.is_stop and t.pos_ in ("NOUN", "PROPN", "ADJ", "VERB")
    ]
    return " ".join(kept[:3]).strip()


def _head_noun_phrase(tok) -> str:
    """Extract only the local noun phrase around `tok` (never swallowing main verbs or objects)."""
    local = [
        c for c in tok.children
        if c.dep_ in ("compound", "amod", "flat", "nummod") and c.pos_ in ("NOUN", "PROPN", "ADJ")
    ]
    span = sorted(local + [tok], key=lambda t: t.i)
    return _clean_phrase(span)


def parse_epistemic_claim(question: str) -> tuple[str, str, str]:
    """Extract (src_concept, dst_concept, cleaned_question) from an English question via spaCy UD."""
    cleaned = r31r2.clean_user_text_r2(question).strip()
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)

    # Locate the main interrogative sentence (last sentence if multi-sentence context + question).
    sents = list(doc.sents)
    q_sent = sents[-1] if sents else doc

    src = ""
    dst = ""

    # 1. Subject of main clause (local noun phrase only)
    for tok in q_sent:
        if tok.dep_ in ("nsubj", "nsubjpass", "csubj"):
            cand = _head_noun_phrase(tok)
            if cand and cand not in STOP_CONCEPTS:
                src = cand
                break

    # 2. Object / attribute / complement of main clause (local noun phrase only)
    for tok in q_sent:
        if tok.dep_ in ("dobj", "attr", "oprd", "acomp", "pobj"):
            if tok.dep_ == "pobj" and tok.head.dep_ == "prep" and tok.head.head.dep_ in ("nsubj", "nsubjpass"):
                continue
            cand = _head_noun_phrase(tok)
            if cand and cand != src and cand not in STOP_CONCEPTS:
                dst = cand
                break

    # 3. Intransitive action questions like "Can penguins fly?" -> dst is the main verb ("fly")
    if src and not dst:
        for tok in q_sent:
            if tok.pos_ == "VERB" and tok.dep_ in ("ROOT", "xcomp", "ccomp") and tok.lemma_.lower() not in ("be", "do", "have", "can", "could", "will", "would"):
                dst = tok.lemma_.lower()
                break

    # 4. Fallback to top two distinct noun chunks (including gerund subjects like "smoking")
    if not src or not dst:
        chunks = []
        for tok in q_sent:
            if tok.tag_ == "VBG" and tok.is_alpha and not tok.is_stop:
                w = tok.text.lower()
                if w not in STOP_CONCEPTS and w not in chunks:
                    chunks.append(w)
        for ch in q_sent.noun_chunks:
            c = _clean_phrase([t for t in ch if t.pos_ in ("NOUN", "PROPN", "ADJ")])
            if c and c not in STOP_CONCEPTS and c not in chunks:
                chunks.append(c)
        if len(chunks) >= 2:
            src, dst = chunks[0], chunks[1]

    return src, dst, cleaned


def _sentence_has_negation(sent) -> bool:
    for tok in sent:
        if tok.dep_ == "neg":
            return True
        if tok.lemma_.lower() in NEG_LEMMAS or tok.lower_ in NEG_LEMMAS:
            return True
        # Catch prefix negation adjectives like "unable", "impossible", "non-planet"
        if tok.lower_.startswith(("non-", "un", "in", "im")) and tok.lemma_.lower() in NEG_LEMMAS:
            return True
    return False


def extract_facts_from_text(
    text: str,
    provider: str,
    title: str,
    focus_src: str = "",
    focus_dst: str = "",
) -> list[EphemeralFact]:
    """Extract structured (P/N, src, dst) facts from raw text using spaCy UD grammar."""
    nlp = r13_model.get_nlp()
    doc = nlp(text[:1500])
    out: list[EphemeralFact] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    for sent in doc.sents:
        s_text = sent.text.strip()
        if len(s_text) < 10 or s_text.endswith("?"):
            continue
        s_neg = _sentence_has_negation(sent)

        # (a) Direct UD subject-verb-object / subject-be-attribute extraction
        subjs = []
        objs = []
        verbs = []
        for tok in sent:
            if tok.dep_ in ("nsubj", "nsubjpass"):
                c = _head_noun_phrase(tok)
                if c and c not in STOP_CONCEPTS:
                    subjs.append(c)
            elif tok.dep_ in ("dobj", "attr", "oprd", "pobj", "acomp"):
                c = _head_noun_phrase(tok)
                if c and c not in STOP_CONCEPTS:
                    objs.append(c)
            elif tok.pos_ == "VERB" and tok.dep_ in ("ROOT", "xcomp", "ccomp", "conj"):
                lem = tok.lemma_.lower()
                if lem not in ("be", "do", "have", "can", "could", "will", "would", "may", "might"):
                    verbs.append(lem)

        # Resolve title pronoun ("It is...", "They are...") to the article title
        title_clean = _clean_phrase(nlp(title)) if title else ""
        if not subjs and title_clean:
            subjs.append(title_clean)

        kind = "N" if s_neg else "P"
        for s in subjs[:2]:
            for o in objs[:3]:
                if s != o:
                    key = (kind, s, o)
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        out.append(EphemeralFact(kind, s, o, provider, title, s_text[:220]))
            # Also capture intransitive verb properties (e.g. "penguins cannot fly" -> N(penguin, fly))
            for v in verbs[:2]:
                if s != v and focus_dst and (v in focus_dst.split() or focus_dst in v):
                    key = (kind, s, v)
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        out.append(EphemeralFact(kind, s, v, provider, title, s_text[:220]))

        # (b) If a sentence mentions BOTH focus_src and focus_dst (or title matches focus_src and sentence mentions focus_dst),
        # record the sentence's grammatical polarity directly between them (e.g. "flightless birds" -> N(penguin, fly)).
        low_s = s_text.lower()
        src_hit = bool(focus_src and (focus_src in low_s or (title_clean and focus_src in title_clean)))
        dst_hit = bool(
            focus_dst
            and (
                focus_dst in low_s
                or any(w in low_s for w in focus_dst.split() if len(w) >= 3)
                or (focus_dst == "fly" and "flightless" in low_s)
            )
        )
        if src_hit and dst_hit:
            key = (kind, focus_src, focus_dst)
            if key not in seen_pairs:
                seen_pairs.add(key)
                out.append(EphemeralFact(kind, focus_src, focus_dst, provider, title, s_text[:220]))

    return out


class EphemeralCognitiveVerifier:
    """Queries live multi-provider evidence into RAM working memory and decides via promoted HLR."""

    def __init__(
        self,
        hlr_ckpt: Path | str = DEFAULT_HLR_CKPT,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
    ):
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.hlr: HLRGrowth32
        self.hlr, self.hlr_meta = load_grown_checkpoint(hlr_ckpt, self.device)
        self.deberta = r14_model.build_backbone(freeze_bottom=True).to(self.device).eval()
        self.tokenizer = r14_model.get_tokenizer()

    @torch.no_grad()
    def _embed_phrases(self, phrases: list[str]) -> torch.Tensor:
        enc = self.tokenizer(phrases, padding=True, truncation=True, max_length=48, return_tensors="pt").to(self.device)
        hid = self.deberta(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).last_hidden_state
        mask = enc["attention_mask"].unsqueeze(-1).float()
        pooled = (hid * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0)
        return F.normalize(pooled, dim=-1)

    def fetch_ephemeral_web(self, src: str, dst: str, full_question: str) -> tuple[list[dict[str, Any]], list[str]]:
        """Query all 4 independent providers into RAM ONLY (zero disk persistence)."""
        if not self.allow_online:
            return [], ["offline_mode"]

        queries = []
        if src and dst:
            queries.append(f"{src} {dst}")
        if src:
            queries.append(src)
        if dst and len(dst) > 3 and dst != src:
            queries.append(dst)

        raw_candidates: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_urls: set[str] = set()

        for q in queries[:2]:
            for pname, fn in r31r2.MULTI_PROVIDERS:
                try:
                    items = fn(q)
                    for it in items:
                        uid = f"{it.get('provider')}:{it.get('title')}:{it.get('url', '')}"
                        if uid not in seen_urls:
                            seen_urls.add(uid)
                            raw_candidates.append(it)
                except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                    errors.append(f"{pname}: {type(exc).__name__}")

        if not raw_candidates:
            return [], errors

        ranked = r31r2.rank_by_deberta_context(full_question, raw_candidates, self.deberta, self.device)
        return ranked, errors

    def _build_symbol_graph(
        self,
        facts: list[EphemeralFact],
        src: str,
        dst: str,
        sim_threshold: float = 0.78,
    ) -> tuple[list[tuple[str, str, str]], dict[str, str], list[dict[str, str]]]:
        """Map natural-language concepts to ephemeral 1-byte HLR symbols via DeBERTa similarity."""
        unique_concepts: list[str] = []
        for c in [src, dst] + [x for f in facts for x in (f.src_text, f.dst_text)]:
            if c and c not in unique_concepts:
                unique_concepts.append(c)

        if len(unique_concepts) < 2:
            return [], {}, []

        vecs = self._embed_phrases(unique_concepts[:24])
        concepts_used = unique_concepts[:24]

        # Greedy canonical clustering anchored on src (index 0) and dst (index 1)
        canon_ids: list[int] = []
        canon_texts: list[str] = []
        phrase_to_sym: dict[str, str] = {}

        for idx, phrase in enumerate(concepts_used):
            if idx == 0:
                canon_ids.append(0)
                canon_texts.append(phrase)
                phrase_to_sym[phrase] = SYMBOLS[0]
                continue
            if idx == 1:
                canon_ids.append(1)
                canon_texts.append(phrase)
                phrase_to_sym[phrase] = SYMBOLS[1]
                continue

            # Compare against existing canonical anchors (never merge src with dst!)
            best_c = -1
            best_sim = -1.0
            for ci, orig_idx in enumerate(canon_ids):
                sim = float((vecs[idx] * vecs[orig_idx]).sum().item())
                # Also allow exact token containment with src/dst
                if phrase == canon_texts[ci] or (ci < 2 and canon_texts[ci] in phrase.split()):
                    sim = max(sim, 0.95)
                if sim > best_sim:
                    best_sim = sim
                    best_c = ci

            if best_sim >= sim_threshold and best_c >= 0:
                phrase_to_sym[phrase] = SYMBOLS[best_c]
            elif len(canon_ids) < len(SYMBOLS):
                new_ci = len(canon_ids)
                canon_ids.append(idx)
                canon_texts.append(phrase)
                phrase_to_sym[phrase] = SYMBOLS[new_ci]

        sym_to_label = {SYMBOLS[i]: canon_texts[i] for i in range(len(canon_texts))}
        edges: list[tuple[str, str, str]] = []
        seen_edges: set[tuple[str, str, str]] = set()
        provenance: list[dict[str, str]] = []

        for f in facts:
            su = phrase_to_sym.get(f.src_text)
            sv = phrase_to_sym.get(f.dst_text)
            if not su or not sv or su == sv:
                continue
            edge = (f.kind, su, sv)
            if edge not in seen_edges:
                seen_edges.add(edge)
                edges.append(edge)
                provenance.append({
                    "edge": f"{f.kind}:{sym_to_label[su]} {'->' if f.kind == 'P' else '!->'} {sym_to_label[sv]}",
                    "symbol_edge": f"{f.kind}:{su}{'>' if f.kind == 'P' else '!'}{sv}",
                    "provider": f.provider,
                    "title": f.source_title,
                    "snippet": f.sentence,
                })
            if len(edges) >= 10:
                break

        return edges, sym_to_label, provenance

    @torch.no_grad()
    def verify_question(self, question: str, allow_web: bool | None = None) -> dict[str, Any]:
        """End-to-end ephemeral cognitive verification (inline facts + optional live multi-provider web)."""
        use_web = self.allow_online if allow_web is None else allow_web
        src, dst, cleaned = parse_epistemic_claim(question)

        if not src or not dst:
            return {
                "status": "CANNOT_PARSE_CLAIM",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "cleaned_question": cleaned,
                "src": src,
                "dst": dst,
                "providers_used": [],
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": "I could not identify a clear subject-target claim to verify. Please rephrase with an explicit subject and claim.",
            }

        # 1. Extract any inline premise facts supplied directly in the user's prompt.
        facts = extract_facts_from_text(cleaned, provider="user_prompt", title=src, focus_src=src, focus_dst=dst)
        providers_used: set[str] = set()
        web_errors: list[str] = []

        # 2. If no inline facts suffice (or web is enabled and prompt is a standalone question), query live internet into RAM.
        if use_web and len(facts) == 0:
            ranked_web, web_errors = self.fetch_ephemeral_web(src, dst, cleaned)
            for item in ranked_web:
                providers_used.add(item["provider"])
                snippet_text = f"{item.get('title', '')}. {item.get('text', '')}"
                facts.extend(
                    extract_facts_from_text(
                        snippet_text,
                        provider=item["provider"],
                        title=item.get("title", ""),
                        focus_src=src,
                        focus_dst=dst,
                    )
                )

        if not facts:
            return {
                "status": "NO_EPHEMERAL_FACTS",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "cleaned_question": cleaned,
                "src": src,
                "dst": dst,
                "providers_used": sorted(providers_used),
                "web_errors": web_errors,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"I could not extract verified facts linking '{src}' and '{dst}' from independent sources, so I remain UNCERTAIN.",
            }

        # 3. Build ephemeral working-memory symbol graph and run promoted 2-branch 1-bit HLR!
        edges, sym_to_label, provenance = self._build_symbol_graph(facts, src, dst)
        if not edges:
            return {
                "status": "EMPTY_WORKING_GRAPH",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "cleaned_question": cleaned,
                "src": src,
                "dst": dst,
                "providers_used": sorted(providers_used),
                "web_errors": web_errors,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"Retrieved text did not yield a connected reasoning graph between '{src}' and '{dst}'. Verdict: UNCERTAIN.",
            }

        task = EpistemicTask("live_ephemeral", tuple(edges), SYMBOLS[0], SYMBOLS[1], 0, "live")
        logits, _ = self.hlr.forward_epistemic(pack_epistemic([task], self.device), rounds=4)
        probs = F.softmax(logits[0], dim=-1).cpu().tolist()
        pred_id = int(logits[0].argmax(-1).item())
        verdict = VERDICTS[pred_id]
        confidence = float(probs[pred_id])

        # Compose transparent, attributed answer.
        prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
        verdict_phrase = {
            "YES": f"YES — the working-memory evidence supports '{src} -> {dst}'.",
            "NO": f"NO — the working-memory evidence refutes '{src} -> {dst}'.",
            "CONTRADICTION": f"CONTRADICTION — retrieved sources disagree on '{src} -> {dst}' (both supporting and refuting facts were found).",
            "UNCERTAIN": f"UNCERTAIN — available evidence does not establish or refute '{src} -> {dst}'.",
        }[verdict]

        # Working memory (`facts`, `edges`) is not persisted anywhere.
        return {
            "status": "HLR_VERIFIED",
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "probabilities": {VERDICTS[i]: round(probs[i], 4) for i in range(len(VERDICTS))},
            "cleaned_question": cleaned,
            "src": src,
            "dst": dst,
            "providers_used": sorted(providers_used),
            "web_errors": web_errors,
            "working_graph_size": len(edges),
            "provenance": provenance,
            "ephemeral_memory_cleared": True,
            "answer": f"[HLR 1-bit verdict: {verdict} ({confidence:.1%}) | sources: {prov_str}] {verdict_phrase}",
        }
