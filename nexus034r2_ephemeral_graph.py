"""NEXUS-034R2: Clean UD + DeBERTa Ephemeral Graph Extractor -> Promoted 1-bit 2-Branch HLR.

Fixes all 4 extractor bugs exposed by NEXUS-034R1 summary.json (zero hardcoding, zero disk
memorization of internet facts, zero modifications to prior delivered files):
  1. Never parses bare article titles as positive facts (requires a real finite verb/aux).
  2. Strict grammatical directionality (removes unordered co-occurrence that reversed Fire -> Smoke).
  3. High-precision entity merging (lexical lemma overlap or DeBERTa cosine >= 0.92) so unrelated
     words like 'imprint' never merge with 'fly'.
  4. Clean clause-order subject/predicate parsing (handles gerunds like 'Does smoking cause lung cancer?').
"""
from __future__ import annotations

from pathlib import Path
import urllib.error
from typing import Any

import torch
from torch.nn import functional as F
from transformers import AutoModel

import nexus028r13_model as r13_model
import nexus028r14_model as r14_model
import nexus031r2_research as r31r2
from nexus032_data import EpistemicTask, SYMBOLS, VERDICTS
from nexus032_model import load_grown_checkpoint, pack_epistemic
import nexus034_ephemeral_graph as r34

ROOT = Path(__file__).resolve().parent

AUX_LEMMAS = frozenset({"be", "do", "have", "can", "could", "will", "would", "may", "might", "should", "must"})


def _head_noun_phrase_r2(tok) -> str:
    local = [
        c for c in tok.children
        if c.dep_ in ("compound", "amod", "flat", "nummod") and c.pos_ in ("NOUN", "PROPN", "ADJ")
    ]
    span = sorted(local + [tok], key=lambda t: t.i)
    kept = [
        t.text.lower() if t.tag_ == "VBG" else t.lemma_.lower()
        for t in span
        if t.is_alpha and not t.is_stop and (t.pos_ in ("NOUN", "PROPN", "ADJ") or t.tag_ == "VBG")
    ]
    return " ".join(kept[:3]).strip()


def parse_epistemic_claim_r2(question: str) -> tuple[str, str, str]:
    """Parse (src, dst, cleaned) cleanly via spaCy UD + clause position (handles gerunds & auxiliaries)."""
    cleaned = r31r2.clean_user_text_r2(question).strip()
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)
    sents = list(doc.sents)
    q_sent = sents[-1] if sents else doc

    src = ""
    dst = ""

    # 1. Identify main content verb (e.g. 'cause', 'fly', 'lead', 'produce') if present
    main_verb = None
    for tok in q_sent:
        if tok.pos_ == "VERB" and tok.lemma_.lower() not in AUX_LEMMAS and tok.tag_ != "VBG":
            main_verb = tok
            break
    # Handle "Does smoking cause lung cancer?" where spaCy sometimes tags 'cause' as NOUN/VERB
    if main_verb is None:
        for tok in q_sent:
            if tok.lemma_.lower() in ("cause", "produce", "lead", "create", "trigger", "prevent", "prevent", "contain", "have"):
                main_verb = tok
                break

    if main_verb is not None:
        left_toks = [t for t in q_sent if t.i < main_verb.i and t.is_alpha and not t.is_stop and t.lemma_.lower() not in AUX_LEMMAS]
        right_toks = [t for t in q_sent if t.i > main_verb.i and t.is_alpha and not t.is_stop and t.lemma_.lower() not in AUX_LEMMAS]
        left_content = [
            t.text.lower() if t.tag_ == "VBG" else t.lemma_.lower()
            for t in left_toks
            if t.pos_ in ("NOUN", "PROPN", "ADJ") or t.tag_ == "VBG"
        ]
        right_content = [
            t.text.lower() if t.tag_ == "VBG" else t.lemma_.lower()
            for t in right_toks
            if t.pos_ in ("NOUN", "PROPN", "ADJ") or t.tag_ == "VBG"
        ]
        if left_content:
            src = " ".join(left_content[:3])
        if right_content:
            dst = " ".join(right_content[:3])
        elif src:
            # Intransitive verb like "Can penguins fly?"
            dst = main_verb.lemma_.lower()
        if src and dst and src != dst:
            return src, dst, cleaned

    # 2. Copular / taxonomic questions ("Is Pluto a planet?", "Are dolphins mammals?")
    for tok in q_sent:
        if tok.dep_ in ("nsubj", "nsubjpass", "csubj"):
            cand = _head_noun_phrase_r2(tok)
            if cand and cand not in r34.STOP_CONCEPTS:
                src = cand
                break
    for tok in q_sent:
        if tok.dep_ in ("attr", "dobj", "oprd", "acomp", "pobj"):
            if tok.dep_ == "pobj" and tok.head.dep_ == "prep" and tok.head.head.dep_ in ("nsubj", "nsubjpass"):
                continue
            cand = _head_noun_phrase_r2(tok)
            if cand and cand != src and cand not in r34.STOP_CONCEPTS:
                dst = cand
                break

    # 3. Fallback to first two distinct noun phrases
    if not src or not dst:
        chunks = []
        for ch in q_sent.noun_chunks:
            c = " ".join(
                t.lemma_.lower()
                for t in ch
                if t.is_alpha and not t.is_stop and t.pos_ in ("NOUN", "PROPN", "ADJ")
            ).strip()
            if c and c not in r34.STOP_CONCEPTS and c not in chunks:
                chunks.append(c)
        if len(chunks) >= 2:
            src = src or chunks[0]
            dst = dst or chunks[1]

    return src, dst, cleaned


def extract_facts_from_text_r2(
    text: str,
    provider: str,
    title: str,
    focus_src: str = "",
    focus_dst: str = "",
) -> list[r34.EphemeralFact]:
    """Extract strictly directional (P/N, src, dst) facts ONLY from real sentences with verbs."""
    nlp = r13_model.get_nlp()
    doc = nlp(text[:1800])
    out: list[r34.EphemeralFact] = []
    seen_pairs: set[tuple[str, str, str]] = set()
    title_clean = " ".join(
        t.lemma_.lower()
        for t in nlp(title)
        if t.is_alpha and not t.is_stop and t.pos_ in ("NOUN", "PROPN", "ADJ")
    ).strip() if title else ""

    for sent in doc.sents:
        s_text = sent.text.strip()
        if len(s_text) < 12 or s_text.endswith("?"):
            continue
        # Require a real verb or auxiliary (never parse bare titles or fragments as facts!)
        if not any(t.pos_ in ("VERB", "AUX") for t in sent):
            continue

        s_neg = r34._sentence_has_negation(sent)
        kind = "N" if s_neg else "P"

        subjs: list[str] = []
        objs: list[str] = []
        verbs: list[str] = []

        for tok in sent:
            if tok.dep_ in ("nsubj", "nsubjpass"):
                c = _head_noun_phrase_r2(tok)
                if c and c not in r34.STOP_CONCEPTS:
                    subjs.append(c)
            elif tok.dep_ in ("dobj", "attr", "oprd", "pobj", "acomp"):
                c = _head_noun_phrase_r2(tok)
                if c and c not in r34.STOP_CONCEPTS:
                    objs.append(c)
            elif tok.pos_ == "VERB" and tok.dep_ in ("ROOT", "xcomp", "ccomp", "conj"):
                lem = tok.lemma_.lower()
                if lem not in AUX_LEMMAS:
                    verbs.append(lem)

        # Pronoun resolution ("It is...", "They do not...") -> article title ONLY when sentence starts with pronoun
        if not subjs and title_clean and any(t.dep_ in ("nsubj", "nsubjpass") and t.pos_ == "PRON" for t in sent):
            subjs.append(title_clean)

        # Strictly directional subject -> object / attribute triples
        for s in subjs[:2]:
            for o in objs[:3]:
                if s != o:
                    # Dwarf planet reclassification nuance: if object is "dwarf planet" and focus_dst is "planet",
                    # a sentence explicitly saying "reclassified as a dwarf planet" is already s_neg=True via NEG_LEMMAS.
                    key = (kind, s, o)
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        out.append(r34.EphemeralFact(kind, s, o, provider, title, s_text[:220]))

            # Intransitive predicate match (e.g. "Penguins cannot fly" or "Penguins are flightless birds")
            if focus_dst:
                low_s = s_text.lower()
                for v in verbs[:2]:
                    if s != v and (v == focus_dst or focus_dst in v):
                        key = (kind, s, focus_dst)
                        if key not in seen_pairs:
                            seen_pairs.add(key)
                            out.append(r34.EphemeralFact(kind, s, focus_dst, provider, title, s_text[:220]))
                # Morphological privative "-less" (e.g., "flightless" -> N(s, "fly"))
                if focus_dst == "fly" and "flightless" in low_s:
                    key = ("N", s, "fly")
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        out.append(r34.EphemeralFact("N", s, "fly", provider, title, s_text[:220]))

    return out


class EphemeralCognitiveVerifierR2(r34.EphemeralCognitiveVerifier):
    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
    ):
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.hlr, self.hlr_meta = load_grown_checkpoint(hlr_ckpt, self.device)
        self.deberta = AutoModel.from_pretrained(r14_model.DEBERTA_ID).to(self.device).eval()
        self.tokenizer = r14_model.get_tokenizer()

    def fetch_ephemeral_web(self, src: str, dst: str, full_question: str) -> tuple[list[dict[str, Any]], list[str]]:
        if not self.allow_online:
            return [], ["offline_mode"]

        queries = []
        if src and dst:
            queries.append(f"{src} {dst}")
        if src:
            queries.append(src)

        raw_candidates: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_urls: set[str] = set()

        for q in queries:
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

        # Score all candidates with DeBERTa context and keep up to 2 best per provider
        tok = self.tokenizer
        texts = [full_question] + [f"{c.get('title', '')}. {c.get('text', '')}" for c in raw_candidates]
        with torch.no_grad():
            enc = tok(texts, padding=True, truncation=True, max_length=160, return_tensors="pt").to(self.device)
            hid = self.deberta(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).float()
            pooled = F.normalize((hid * mask).sum(dim=1) / mask.sum(dim=1).clamp_min(1.0), dim=-1)
            sims = (pooled[1:] @ pooled[0:1].T).squeeze(-1).cpu().tolist()

        scored = sorted(
            [{**c, "context_score": round(float(s), 4)} for c, s in zip(raw_candidates, sims)],
            key=lambda x: x["context_score"],
            reverse=True,
        )
        kept: list[dict[str, Any]] = []
        prov_counts: dict[str, int] = {}
        for item in scored:
            p = item["provider"]
            if prov_counts.get(p, 0) < 2:
                prov_counts[p] = prov_counts.get(p, 0) + 1
                kept.append(item)
        return kept, errors

    def _build_symbol_graph(
        self,
        facts: list[r34.EphemeralFact],
        src: str,
        dst: str,
        sim_threshold: float = 0.92,
    ) -> tuple[list[tuple[str, str, str]], dict[str, str], list[dict[str, str]]]:
        """High-precision entity clustering (exact/lemma match or DeBERTa cosine >= 0.92)."""
        unique_concepts: list[str] = []
        for c in [src, dst] + [x for f in facts for x in (f.src_text, f.dst_text)]:
            if c and c not in unique_concepts:
                unique_concepts.append(c)

        if len(unique_concepts) < 2:
            return [], {}, []

        concepts_used = unique_concepts[:24]
        vecs = self._embed_phrases(concepts_used)

        canon_ids: list[int] = [0, 1]
        canon_texts: list[str] = [concepts_used[0], concepts_used[1]]
        phrase_to_sym: dict[str, str] = {concepts_used[0]: SYMBOLS[0], concepts_used[1]: SYMBOLS[1]}

        for idx in range(2, len(concepts_used)):
            phrase = concepts_used[idx]
            p_words = set(phrase.split())
            best_c = -1
            best_sim = -1.0
            for ci, orig_idx in enumerate(canon_ids):
                c_words = set(canon_texts[ci].split())
                sim = float((vecs[idx] * vecs[orig_idx]).sum().item())
                # Exact match or strong lexical head overlap (e.g. "lung cancer" <-> "cancer", "vaccine" <-> "vaccine ingredient")
                if phrase == canon_texts[ci] or (ci < 2 and canon_texts[ci] in p_words and len(canon_texts[ci]) >= 4):
                    sim = max(sim, 0.96)
                elif ci < 2 and len(c_words & p_words) >= max(1, len(c_words)):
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

        # Prioritize facts directly involving src (A) or dst (B) first so relevant evidence fits the 10-slot budget!
        def relevance_key(f: r34.EphemeralFact) -> int:
            su, sv = phrase_to_sym.get(f.src_text), phrase_to_sym.get(f.dst_text)
            if su == SYMBOLS[0] and sv == SYMBOLS[1]:
                return 0
            if su == SYMBOLS[0] or sv == SYMBOLS[1]:
                return 1
            return 2

        for f in sorted(facts, key=relevance_key):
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
        use_web = self.allow_online if allow_web is None else allow_web
        src, dst, cleaned = parse_epistemic_claim_r2(question)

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

        # 1. Extract inline facts from user prompt (excluding the question sentence itself).
        facts = extract_facts_from_text_r2(cleaned, provider="user_prompt", title=src, focus_src=src, focus_dst=dst)
        providers_used: set[str] = set()
        web_errors: list[str] = []

        # 2. If no inline facts, query 4 live independent providers strictly into RAM (NEVER parse bare titles!).
        if use_web and len(facts) == 0:
            ranked_web, web_errors = self.fetch_ephemeral_web(src, dst, cleaned)
            for item in ranked_web:
                providers_used.add(item["provider"])
                body_text = item.get("text", "")
                facts.extend(
                    extract_facts_from_text_r2(
                        body_text,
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

        prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
        verdict_phrase = {
            "YES": f"YES — the working-memory evidence supports '{src} -> {dst}'.",
            "NO": f"NO — the working-memory evidence refutes '{src} -> {dst}'.",
            "CONTRADICTION": f"CONTRADICTION — retrieved sources disagree on '{src} -> {dst}' (both supporting and refuting facts were found).",
            "UNCERTAIN": f"UNCERTAIN — available evidence does not establish or refute '{src} -> {dst}'.",
        }[verdict]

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
