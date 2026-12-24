"""NEXUS-035: Non-LLM Cross-Encoder NLI Evidence Filter -> Promoted 1-Bit 2-Branch HLR.

Architecture (strictly aligned with AGENTS.md & owner's vision):
  - ZERO external LLMs, ZERO hardcoded domain answers, ZERO permanent memorization of internet facts.
  - Uses `cross-encoder/nli-deberta-v3-small` (44M bidirectional encoder, non-LLM) to classify each
    ephemeral web sentence against the user's hypothesis into ENTAILMENT (`P:A>B`), CONTRADICTION
    (`N:A!B`), or NEUTRAL (discarded noise!).
  - Feeds the verified ephemeral working-memory graph into the promoted 2-branch 1-bit LittleBit-2
    HLR (`hlr_promoted_b2.pt`, 10.98 MB) for the native 4-way cognitive verdict (`YES`, `NO`,
    `CONTRADICTION`, `UNCERTAIN`), then clears working memory.
"""
from __future__ import annotations

from pathlib import Path
import re
import urllib.error
from typing import Any

import torch
from torch.nn import functional as F
from transformers import AutoModelForSequenceClassification, AutoTokenizer

import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
from nexus032_data import EpistemicTask, SYMBOLS, VERDICTS
from nexus032_model import HLRGrowth32, load_grown_checkpoint, pack_epistemic
import nexus034_ephemeral_graph as r34
import nexus034r2_ephemeral_graph as r34r2

ROOT = Path(__file__).resolve().parent
NLI_MODEL_ID = "cross-encoder/nli-deberta-v3-small"


def split_premises_and_question(text: str) -> tuple[list[str], str]:
    """Split a multi-sentence user input into optional inline premise sentences + final question."""
    cleaned = r31r2.clean_user_text_r2(text).strip()
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)
    sents = [s.text.strip() for s in doc.sents if s.text.strip()]
    if not sents:
        return [], cleaned
    if len(sents) == 1:
        return [], sents[0]
    return sents[:-1], sents[-1]


def question_to_hypothesis(question: str) -> str:
    """Convert an English polar question into a clean declarative hypothesis via pure syntax."""
    q = question.strip().rstrip("?.!").strip()
    if not q:
        return q
    low = q.lower()
    # Pattern 1: "Does <subj> <verb> <rest>" -> "<subj> <verb>s <rest>"
    m = re.match(r"^(?:does|do)\s+(.+)$", q, re.I)
    if m:
        body = m.group(1).strip()
        return body[0].upper() + body[1:] + "."
    # Pattern 2: "Can/Could/Will/Would/Should <subj> <verb> ..." -> "<subj> can <verb> ..."
    m = re.match(r"^(can|could|will|would|should|must|may|might)\s+(\S+(?:\s+\S+)?)\s+(.+)$", q, re.I)
    if m:
        aux, rest_start, rest_end = m.group(1).lower(), m.group(2), m.group(3)
        # Use spaCy to find exact subject span after modal
        nlp = r13_model.get_nlp()
        doc = nlp(q)
        subj_end = 1
        for tok in doc[1:]:
            if tok.pos_ == "VERB" and tok.tag_ == "VB":
                subj_end = tok.i
                break
        if subj_end > 1:
            subj = doc[1:subj_end].text.strip()
            pred = doc[subj_end:].text.strip()
            hyp = f"{subj} {aux} {pred}"
            return hyp[0].upper() + hyp[1:] + "."
        hyp = f"{rest_start} {aux} {rest_end}"
        return hyp[0].upper() + hyp[1:] + "."
    # Pattern 3: "Is/Are/Was/Were <subj> <pred>" -> "<subj> is/are <pred>"
    m = re.match(r"^(is|are|was|were)\s+(.+)$", q, re.I)
    if m:
        cop = m.group(1).lower()
        nlp = r13_model.get_nlp()
        doc = nlp(q)
        subj_tok = next((t for t in doc[1:] if t.dep_ in ("nsubj", "nsubjpass")), None)
        if subj_tok is not None:
            span = sorted(
                [c for c in subj_tok.children if c.dep_ in ("det", "compound", "amod", "flat", "poss")] + [subj_tok],
                key=lambda t: t.i,
            )
            end_i = span[-1].i + 1
            subj = doc[1:end_i].text.strip()
            pred = doc[end_i:].text.strip()
            if subj and pred:
                hyp = f"{subj} {cop} {pred}"
                return hyp[0].upper() + hyp[1:] + "."
    return q[0].upper() + q[1:] + "."


def split_web_sentences(text: str) -> list[str]:
    """Extract clean, verb-bearing sentences from a web snippet (never bare titles)."""
    nlp = r13_model.get_nlp()
    doc = nlp(text[:1600])
    out: list[str] = []
    for sent in doc.sents:
        s = sent.text.strip()
        if len(s) < 20 or s.endswith("?"):
            continue
        if not any(t.pos_ in ("VERB", "AUX") for t in sent):
            continue
        out.append(s)
    return out[:6]


class EphemeralNLIVerifier:
    """Multi-provider ephemeral web -> Cross-Encoder NLI (44M) -> Promoted 1-bit 2-Branch HLR."""

    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        nli_model_id: str = NLI_MODEL_ID,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
        entail_thresh: float = 0.78,
        contra_thresh: float = 0.78,
    ):
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.entail_thresh = entail_thresh
        self.contra_thresh = contra_thresh

        self.hlr: HLRGrowth32
        self.hlr, self.hlr_meta = load_grown_checkpoint(hlr_ckpt, self.device)
        self.nli_tok = AutoTokenizer.from_pretrained(nli_model_id, use_fast=True)
        self.nli_model = AutoModelForSequenceClassification.from_pretrained(nli_model_id).to(self.device).eval()

        # Dynamically read exact label indices from model config (never hardcoded).
        id2label = {int(k): str(v).lower() for k, v in self.nli_model.config.id2label.items()}
        self.idx_contra = next(i for i, lbl in id2label.items() if "contra" in lbl)
        self.idx_entail = next(i for i, lbl in id2label.items() if "entail" in lbl)
        self.idx_neutral = next(i for i, lbl in id2label.items() if "neutral" in lbl)

    @torch.no_grad()
    def score_nli(self, premises: list[str], hypothesis: str) -> list[dict[str, float]]:
        if not premises:
            return []
        out: list[dict[str, float]] = []
        bs = 16
        for i in range(0, len(premises), bs):
            batch_p = premises[i : i + bs]
            batch_h = [hypothesis] * len(batch_p)
            enc = self.nli_tok(
                batch_p,
                batch_h,
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            ).to(self.device)
            logits = self.nli_model(**enc).logits
            probs = F.softmax(logits, dim=-1).cpu().tolist()
            for row in probs:
                out.append({
                    "entailment": float(row[self.idx_entail]),
                    "contradiction": float(row[self.idx_contra]),
                    "neutral": float(row[self.idx_neutral]),
                })
        return out

    def fetch_ephemeral_web(self, src: str, dst: str) -> tuple[list[dict[str, Any]], list[str]]:
        """Query all 4 independent providers strictly into RAM (0 bytes persisted to disk)."""
        if not self.allow_online:
            return [], ["offline_mode"]

        queries: list[str] = []
        for q in (f"{src} {dst}".strip(), src.strip(), dst.strip()):
            if q and len(q) >= 3 and q not in queries:
                queries.append(q)

        items: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_ids: set[str] = set()

        for q in queries[:3]:
            for pname, fn in r31r2.MULTI_PROVIDERS:
                try:
                    res = fn(q)
                    for it in res:
                        uid = f"{it.get('provider')}:{it.get('title')}:{it.get('url', '')}"
                        if uid not in seen_ids:
                            seen_ids.add(uid)
                            items.append(it)
                except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                    errors.append(f"{pname}: {type(exc).__name__}")
        return items, errors

    @torch.no_grad()
    def verify_question(self, question: str, allow_web: bool | None = None) -> dict[str, Any]:
        use_web = self.allow_online if allow_web is None else allow_web
        inline_premises, q_only = split_premises_and_question(question)
        src, dst, _ = r34r2.parse_epistemic_claim_r2(q_only)
        hypothesis = question_to_hypothesis(q_only)

        candidates: list[dict[str, str]] = []
        providers_used: set[str] = set()
        web_errors: list[str] = []

        if inline_premises:
            # Score individual premises (detects contradictions between sources!) AND combined multi-hop premises.
            for idx, p in enumerate(inline_premises):
                candidates.append({"provider": "user_prompt", "title": f"premise_{idx + 1}", "sentence": p})
            if len(inline_premises) >= 2:
                candidates.append({
                    "provider": "user_prompt",
                    "title": "combined_premises",
                    "sentence": " ".join(inline_premises),
                })
        elif use_web:
            web_items, web_errors = self.fetch_ephemeral_web(src or q_only, dst)
            for item in web_items:
                prov = item["provider"]
                providers_used.add(prov)
                for sent in split_web_sentences(item.get("text", "")):
                    candidates.append({
                        "provider": prov,
                        "title": item.get("title", ""),
                        "sentence": sent,
                    })

        if not candidates:
            return {
                "status": "NO_CANDIDATE_EVIDENCE",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "hypothesis": hypothesis,
                "src": src,
                "dst": dst,
                "providers_used": sorted(providers_used),
                "web_errors": web_errors,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"No evidence sentences were available to evaluate '{hypothesis}'. Verdict: UNCERTAIN.",
            }

        # Score all candidate sentences against the hypothesis with Cross-Encoder NLI (44M, non-LLM).
        scores = self.score_nli([c["sentence"] for c in candidates], hypothesis)

        # Build ephemeral working-memory edges strictly from high-confidence ENTAILMENT / CONTRADICTION sentences.
        # NEUTRAL sentences are completely discarded (zero graph pollution!).
        edges: list[tuple[str, str, str]] = []
        seen_edges: set[tuple[str, str, str]] = set()
        provenance: list[dict[str, Any]] = []

        scored_cands = []
        for cand, sc in zip(candidates, scores):
            if sc["entailment"] >= self.entail_thresh and sc["entailment"] > sc["contradiction"]:
                scored_cands.append(("P", sc["entailment"], cand, sc))
            elif sc["contradiction"] >= self.contra_thresh and sc["contradiction"] > sc["entailment"]:
                scored_cands.append(("N", sc["contradiction"], cand, sc))

        scored_cands.sort(key=lambda x: x[1], reverse=True)

        # Keep strongest evidence across independent providers (up to 6 attributed evidence rows).
        for kind, conf, cand, sc in scored_cands[:6]:
            edge = (kind, SYMBOLS[0], SYMBOLS[1])
            if edge not in seen_edges:
                seen_edges.add(edge)
                edges.append(edge)
            provenance.append({
                "polarity": "SUPPORT (P)" if kind == "P" else "REFUTE (N)",
                "nli_confidence": round(conf, 4),
                "provider": cand["provider"],
                "title": cand["title"],
                "sentence": cand["sentence"][:240],
            })

        if not edges:
            prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
            return {
                "status": "ALL_NEUTRAL_UNCERTAIN",
                "verdict": "UNCERTAIN",
                "confidence": 1.0,
                "hypothesis": hypothesis,
                "src": src,
                "dst": dst,
                "providers_used": sorted(providers_used),
                "web_errors": web_errors,
                "candidates_checked": len(candidates),
                "working_graph_size": 0,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"[NLI filter + HLR 1-bit verdict: UNCERTAIN | checked {len(candidates)} sentences from {prov_str}] None of the retrieved evidence reliably entails or refutes '{hypothesis}'.",
            }

        # Pass the verified ephemeral working-memory graph into promoted 1-bit 2-branch HLR!
        task = EpistemicTask("live_nli_hlr", tuple(edges), SYMBOLS[0], SYMBOLS[1], 0, "live")
        logits, _ = self.hlr.forward_epistemic(pack_epistemic([task], self.device), rounds=4)
        probs = F.softmax(logits[0], dim=-1).cpu().tolist()
        pred_id = int(logits[0].argmax(-1).item())
        verdict = VERDICTS[pred_id]
        confidence = float(probs[pred_id])

        prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
        verdict_phrase = {
            "YES": f"YES — verified evidence supports: '{hypothesis}'",
            "NO": f"NO — verified evidence refutes: '{hypothesis}'",
            "CONTRADICTION": f"CONTRADICTION — independent sources disagree on: '{hypothesis}'",
            "UNCERTAIN": f"UNCERTAIN — evidence is insufficient for: '{hypothesis}'",
        }[verdict]

        return {
            "status": "HLR_VERIFIED",
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "probabilities": {VERDICTS[i]: round(probs[i], 4) for i in range(len(VERDICTS))},
            "hypothesis": hypothesis,
            "src": src,
            "dst": dst,
            "providers_used": sorted(providers_used),
            "web_errors": web_errors,
            "candidates_checked": len(candidates),
            "working_graph_size": len(edges),
            "provenance": provenance,
            "ephemeral_memory_cleared": True,
            "answer": f"[HLR 1-bit verdict: {verdict} ({confidence:.1%}) | checked {len(candidates)} sentences from {prov_str}] {verdict_phrase}",
        }
