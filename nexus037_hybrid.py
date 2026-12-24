"""NEXUS-037: Hybrid Grounded TRIL-Nexus (1-Bit HLR Arbiter + Local Flan-T5-Base 250M Synthesis).

Owner-approved Option 2 experiment (anchored against immutable pure-TRIL milestone
`runs/MILESTONE_PRE_SEQ2SEQ_PURE_TRIL_v1/guard_manifest.json`).
  - Quantitative counting & polar/causal/contradiction verification stay strictly inside TRIL
    (`hlr_promoted_b2.pt` 10.98 MB 1-bit + NLI 44M + parallel 4-provider ephemeral web, 0 disk bytes).
  - Open-ended, comparative, and interpolative synthesis (`what does the third?`, `What is ...?`)
    uses local `google/flan-t5-base` (250M, FP16 ~500 MB VRAM) strictly grounded on the user's
    inline premises (offline-first) or live attributed ephemeral web snippets.
"""
from __future__ import annotations

from pathlib import Path
import time
from typing import Any

import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

import nexus034_ephemeral_graph as r34
import nexus036_unified as r36
import nexus036r1_unified as r36r1

ROOT = Path(__file__).resolve().parent
SEQ2SEQ_MODEL_ID = "google/flan-t5-base"


class HybridTRILEngine(r36r1.UnifiedCognitiveEngineR1):
    """TRIL-Nexus 1-bit HLR arbiter + grounded local Flan-T5-base English synthesizer."""

    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        seq2seq_model_id: str = SEQ2SEQ_MODEL_ID,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
        web_timeout_sec: float = 4.5,
    ):
        # Initialize TRIL 1-bit HLR + NLI (skip loading SQuAD2 QA since Flan-T5-base handles open QA + synthesis)
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.web_timeout_sec = web_timeout_sec

        import nexus035_nli_bridge as r35
        self.nli_verifier = r35.EphemeralNLIVerifier(
            hlr_ckpt=hlr_ckpt,
            nli_model_id=r35.NLI_MODEL_ID,
            device=self.device,
            allow_online=allow_online,
            entail_thresh=0.78,
            contra_thresh=0.78,
        )

        self.s2s_tok = AutoTokenizer.from_pretrained(seq2seq_model_id)
        dtype = torch.float16 if self.device.type == "cuda" else torch.float32
        self.s2s_model = (
            AutoModelForSeq2SeqLM.from_pretrained(seq2seq_model_id, dtype=dtype)
            .to(self.device)
            .eval()
        )

    @torch.no_grad()
    def _synthesize(self, prompt: str, max_new_tokens: int = 80) -> str:
        enc = self.s2s_tok(prompt, truncation=True, max_length=512, return_tensors="pt").to(self.device)
        out = self.s2s_model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            num_beams=3,
            early_stopping=True,
            no_repeat_ngram_size=3,
        )
        return self.s2s_tok.decode(out[0], skip_special_tokens=True).strip()

    def _run_open_qa(self, question: str, premises: list[str], allow_web: bool) -> dict[str, Any]:
        # 1. Offline-first on inline premises (interpolative / comparative / reasoning synthesis!)
        if premises:
            ctx = " ".join(premises)
            if r36r1.OPINION_TRADEOFF_RE.search(question):
                prompt = (
                    "Read the situation carefully. Explain briefly the trade-off between the two options "
                    "and state honestly that the winner is uncertain without more details.\n"
                    f"Situation: {ctx}\nQuestion: {question}\nAnswer:"
                )
            else:
                prompt = (
                    "Read the facts carefully and deduce the logical answer in one clear, complete sentence.\n"
                    f"Facts: {ctx}\nQuestion: {question}\nLogical answer:"
                )
            text = self._synthesize(prompt, max_new_tokens=72)
            return {
                "route": "HYBRID_SYNTHESIS_OFFLINE",
                "verdict": text,
                "confidence": 1.0,
                "providers_used": [],
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"Answer: {text} (from your premises)",
            }

        # 2. Standalone open-world question -> Parallel 4-provider ephemeral web -> Grounded Flan-T5 synthesis!
        queries = r36r1._extract_entity_queries(question) or [question.rstrip("?").strip()]
        web_items, _ = self.fetch_ephemeral_web_parallel(queries)
        providers_used = sorted({it["provider"] for it in web_items})

        # Prioritize Wikipedia & DuckDuckGo clean summaries first, then Wikidata/OpenAlex
        prio = {"wikipedia": 0, "duckduckgo": 1, "wikidata": 2, "openalex": 3}
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))

        snippets = []
        provenance = []
        for it in web_items[:5]:
            txt = (it.get("text") or "").strip()
            if txt:
                snippets.append(f"[{it['provider']}: {it.get('title', '')}] {txt[:260]}")
                provenance.append({
                    "provider": it["provider"],
                    "title": it.get("title", ""),
                    "polarity": "SOURCE",
                    "nli_confidence": 1.0,
                    "sentence": txt[:180],
                })

        if not snippets:
            return {
                "route": "HYBRID_SYNTHESIS_WEB",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "providers_used": providers_used,
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": "Answer: I could not retrieve relevant evidence from the internet to answer that reliably.",
            }

        evidence_block = "\n".join(snippets)
        prompt = (
            "Answer the question concisely using ONLY the retrieved evidence below. "
            "If the evidence does not contain the answer, say 'I do not have enough evidence.'\n"
            f"Evidence:\n{evidence_block}\nQuestion: {question}\nAnswer:"
        )
        text = self._synthesize(prompt, max_new_tokens=72)
        src_note = ", ".join(providers_used)
        return {
            "route": "HYBRID_SYNTHESIS_WEB",
            "verdict": text,
            "confidence": 1.0,
            "providers_used": providers_used,
            "provenance": provenance,
            "ephemeral_memory_cleared": True,
            "answer": f"Answer: {text} (Sources: {src_note})",
        }
