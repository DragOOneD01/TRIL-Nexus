"""NEXUS-036R1: Human-Readable Unified Cognitive Engine (Offline-First + Parallel 4-Provider Web).

Reuses nexus036_unified without modifying prior delivered files, adding:
  1. Clean, human-readable answers (no cryptic debug tags).
  2. Strict 2-concept relevance filter on live web evidence (both subject & target lemmas required,
     preventing off-topic heart-disease or book-publisher snippets from causing false contradictions).
  3. Clean entity-level queries for Wikipedia/Wikidata on open 'What/Who/Which' questions.
  4. Calibrated SQuAD2.0 abstention margin (`>= 3.0` on inline premises) for genuine trade-offs.
"""
from __future__ import annotations

from pathlib import Path
import re
import time
from typing import Any

import torch
from torch.nn import functional as F

import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
from nexus032_data import EpistemicTask, SYMBOLS, VERDICTS
import nexus034_ephemeral_graph as r34
import nexus034r2_ephemeral_graph as r34r2
import nexus035_nli_bridge as r35
import nexus036_unified as r36

ROOT = Path(__file__).resolve().parent

OPINION_TRADEOFF_RE = re.compile(r"\b(?:do you think|would win|will win|who wins|which .* better)\b", re.I)


def _stem_hit(words: set[str], target_lemmas: set[str]) -> bool:
    for t in target_lemmas:
        if t in words:
            return True
        if len(t) >= 3 and any(w.startswith(t[:3]) for w in words):
            return True
        # Privative morphology (e.g. 'fly' <-> 'flightless' / 'flight')
        if t == "fly" and any(w.startswith("flight") for w in words):
            return True
    return False


def _sentence_matches_claim(sentence: str, src: str, dst: str) -> bool:
    """Require a web sentence to reference BOTH the subject and target concepts of the claim."""
    s_lemmas = r36._content_lemmas(sentence)
    s_raw = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", sentence)}
    s_all = s_lemmas | s_raw
    src_l = r36._content_lemmas(src) if src else set()
    dst_l = r36._content_lemmas(dst) if dst else set()
    if src_l and dst_l:
        return _stem_hit(s_all, src_l) and _stem_hit(s_all, dst_l)
    if src_l:
        return _stem_hit(s_all, src_l)
    return True


def _extract_entity_queries(question: str) -> list[str]:
    """Extract clean Wikipedia-friendly entity queries (proper nouns + key noun phrases)."""
    nlp = r13_model.get_nlp()
    doc = nlp(question)
    queries: list[str] = []

    # 1. Proper nouns / named entities first (e.g. 'France', 'Albert Einstein')
    for ent in doc.ents:
        t = ent.text.strip()
        if len(t) >= 3 and t not in queries:
            queries.append(t)
    for tok in doc:
        if tok.pos_ == "PROPN" and len(tok.text) >= 3 and tok.text not in queries:
            queries.append(tok.text)

    # 2. Sub-queries from NEXUS-031R2
    sub_q, _ = r31r2.decompose_queries_r2(question)
    for q in sub_q:
        if q not in queries:
            queries.append(q)

    return queries[:3]


def _human_polar_answer(verdict: str, confidence: float, hypothesis: str, providers: list[str], cond_sent: str | None = None) -> str:
    hyp_clean = hypothesis.rstrip(".").strip()
    hyp_low = hyp_clean[0].lower() + hyp_clean[1:] if hyp_clean else hyp_clean
    src_note = f"Sources: {', '.join(providers)}" if providers else "from your premises"

    if verdict == "YES":
        prefix = f"If {cond_sent.rstrip('.').lower()}, yes — " if cond_sent else "Yes — "
        return f"Answer: {prefix}{hyp_low}. ({confidence:.0%} confidence, {src_note})"
    if verdict == "NO":
        prefix = f"If {cond_sent.rstrip('.').lower()}, no — " if cond_sent else "No — "
        return f"Answer: {prefix}it is false that {hyp_low}. ({confidence:.0%} confidence, {src_note})"
    if verdict == "CONTRADICTION":
        return f"Answer: The sources disagree on whether {hyp_low} (both supporting and refuting evidence were found; {src_note})."
    return f"Answer: I cannot be sure whether {hyp_low} — there is not enough clear evidence ({src_note})."


class UnifiedCognitiveEngineR1(r36.UnifiedCognitiveEngine):
    @torch.no_grad()
    def _run_epistemic_hlr(
        self,
        question: str,
        premises: list[str],
        allow_web: bool,
    ) -> dict[str, Any]:
        cond_sent, cond_hyp = r36._extract_conditional_pair(question)
        if cond_sent is not None:
            hypothesis = cond_hyp
            local_premises = list(premises) + [cond_sent]
            candidates = [{"provider": "user_prompt", "title": "conditional_premise", "sentence": " ".join(local_premises)}]
            if premises:
                candidates.append({"provider": "user_prompt", "title": "condition_only", "sentence": cond_sent})
            providers_used: set[str] = set()
        elif premises:
            hypothesis = r35.question_to_hypothesis(question)
            providers_used = set()
            candidates = []
            if len(premises) >= 2:
                candidates.append({"provider": "user_prompt", "title": "combined_premises", "sentence": " ".join(premises)})
                target_lemmas = r36._content_lemmas(hypothesis)
                for idx, p in enumerate(premises):
                    if len(r36._content_lemmas(p) & target_lemmas) >= min(2, len(target_lemmas)):
                        candidates.append({"provider": "user_prompt", "title": f"premise_{idx + 1}", "sentence": p})
            else:
                candidates.append({"provider": "user_prompt", "title": "premise_1", "sentence": premises[0]})
        else:
            src, dst, _ = r34r2.parse_epistemic_claim_r2(question)
            hypothesis = r35.question_to_hypothesis(question)
            queries = [q for q in (f"{src} {dst}".strip(), src.strip(), dst.strip()) if len(q) >= 3]
            if not queries:
                queries = [question.rstrip("?").strip()]
            web_items, _ = self.fetch_ephemeral_web_parallel(queries)
            providers_used = {it["provider"] for it in web_items}
            candidates = []
            for item in web_items:
                for sent in r35.split_web_sentences(item.get("text", "")):
                    # Strict 2-concept relevance filter: must mention BOTH src and dst!
                    if _sentence_matches_claim(sent, src, dst):
                        candidates.append({
                            "provider": item["provider"],
                            "title": item.get("title", ""),
                            "sentence": sent,
                        })

        prov_list = sorted(providers_used)
        if not candidates:
            return {
                "route": "EPISTEMIC_HLR",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "hypothesis": hypothesis,
                "providers_used": prov_list,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": _human_polar_answer("UNCERTAIN", 0.0, hypothesis, prov_list, cond_sent),
            }

        scores = self.nli_verifier.score_nli([c["sentence"] for c in candidates], hypothesis)
        scored_cands = []
        for cand, sc in zip(candidates, scores):
            if sc["entailment"] >= 0.78 and sc["entailment"] > sc["contradiction"]:
                scored_cands.append(("P", sc["entailment"], cand))
            elif sc["contradiction"] >= 0.78 and sc["contradiction"] > sc["entailment"]:
                scored_cands.append(("N", sc["contradiction"], cand))

        scored_cands.sort(key=lambda x: x[1], reverse=True)

        if premises and cond_sent is None and any(c["title"] == "combined_premises" for _, _, c in scored_cands):
            has_neg = any(r34._sentence_has_negation(r13_model.get_nlp()(p)) for p in premises)
            if not has_neg:
                scored_cands = [x for x in scored_cands if x[0] == "P"]

        edges: list[tuple[str, str, str]] = []
        seen_edges: set[tuple[str, str, str]] = set()
        provenance: list[dict[str, Any]] = []
        for kind, conf, cand in scored_cands[:6]:
            edge = (kind, SYMBOLS[0], SYMBOLS[1])
            if edge not in seen_edges:
                seen_edges.add(edge)
                edges.append(edge)
            provenance.append({
                "polarity": "SUPPORT" if kind == "P" else "REFUTE",
                "nli_confidence": round(conf, 4),
                "provider": cand["provider"],
                "title": cand["title"],
                "sentence": cand["sentence"][:220],
            })

        if not edges:
            return {
                "route": "EPISTEMIC_HLR",
                "verdict": "UNCERTAIN",
                "confidence": 1.0,
                "hypothesis": hypothesis,
                "providers_used": prov_list,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": _human_polar_answer("UNCERTAIN", 1.0, hypothesis, prov_list, cond_sent),
            }

        task = EpistemicTask("unified_hlr_r1", tuple(edges), SYMBOLS[0], SYMBOLS[1], 0, "live")
        logits, _ = self.nli_verifier.hlr.forward_epistemic(r35.pack_epistemic([task], self.device), rounds=4)
        probs = F.softmax(logits[0], dim=-1).cpu().tolist()
        pred_id = int(logits[0].argmax(-1).item())
        verdict = VERDICTS[pred_id]
        confidence = float(probs[pred_id])

        return {
            "route": "EPISTEMIC_HLR",
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "hypothesis": hypothesis,
            "providers_used": prov_list,
            "provenance": provenance,
            "ephemeral_memory_cleared": True,
            "answer": _human_polar_answer(verdict, confidence, hypothesis, prov_list, cond_sent),
        }

    def _run_open_qa(self, question: str, premises: list[str], allow_web: bool) -> dict[str, Any]:
        if premises:
            # Subjective/trade-off outcome questions over inline premises -> honest abstention unless explicit outcome exists
            if OPINION_TRADEOFF_RE.search(question):
                return {
                    "route": "EXTRACTIVE_QA_OFFLINE",
                    "verdict": "UNCERTAIN",
                    "confidence": 1.0,
                    "providers_used": [],
                    "provenance": [],
                    "ephemeral_memory_cleared": True,
                    "answer": "Answer: I cannot pick a guaranteed winner — your description is a trade-off between competing strengths without decisive combat rules.",
                }
            ctx_list = [{"provider": "user_prompt", "title": "inline_premises", "text": " ".join(premises)}]
            qa_res = self.extract_qa_answer(question, ctx_list)
            if qa_res["answered"] and qa_res["margin"] >= 3.0:
                return {
                    "route": "EXTRACTIVE_QA_OFFLINE",
                    "verdict": qa_res["verdict"],
                    "confidence": qa_res["confidence"],
                    "providers_used": [],
                    "provenance": [qa_res],
                    "ephemeral_memory_cleared": True,
                    "answer": f"Answer: {qa_res['verdict']}. ({qa_res['confidence']:.0%} confidence, from your premises)",
                }
            return {
                "route": "EXTRACTIVE_QA_OFFLINE",
                "verdict": "UNCERTAIN",
                "confidence": qa_res["confidence"],
                "providers_used": [],
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": "Answer: I cannot determine that reliably from the given premises alone.",
            }

        queries = _extract_entity_queries(question) or [question.rstrip("?").strip()]
        web_items, _ = self.fetch_ephemeral_web_parallel(queries)
        providers_used = sorted({it["provider"] for it in web_items})
        ctx_list = [
            {"provider": it["provider"], "title": it.get("title", ""), "text": it.get("text", "")}
            for it in web_items
            if it.get("text")
        ]
        qa_res = self.extract_qa_answer(question, ctx_list)
        if qa_res["answered"]:
            return {
                "route": "EXTRACTIVE_QA_WEB",
                "verdict": qa_res["verdict"],
                "confidence": qa_res["confidence"],
                "providers_used": providers_used,
                "provenance": [qa_res],
                "ephemeral_memory_cleared": True,
                "answer": f"Answer: {qa_res['verdict']}. ({qa_res['confidence']:.0%} confidence | Source: {qa_res['provider']} — {qa_res['title']})",
            }
        return {
            "route": "EXTRACTIVE_QA_WEB",
            "verdict": "UNCERTAIN",
            "confidence": qa_res["confidence"],
            "providers_used": providers_used,
            "provenance": [],
            "ephemeral_memory_cleared": True,
            "answer": f"Answer: I could not find a clear answer in the retrieved sources ({', '.join(providers_used) or 'none'}).",
        }

    def answer_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        res = super().answer_turn(text, allow_web=allow_web)
        # Make counting answers clean and human-readable too
        for sa in res["sub_answers"]:
            if sa.get("route") == "QUANTITATIVE_COUNTING":
                sa["answer"] = f"Answer: You have {sa['verdict']} (counted directly from your premises)."
        return res
