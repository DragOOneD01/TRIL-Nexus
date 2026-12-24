"""NEXUS-036: Unified Cognitive Architecture (Offline-First + Parallel 4-Provider Ephemeral Web).

Zero external LLMs, zero hardcoded domain answers, zero permanent internet memorization.
Unifies:
  1. Multi-question decomposition (answers every '?' in a multi-question turn using shared premises).
  2. Offline-first structural routing (self-contained puzzles/premises NEVER waste time on web calls).
  3. Parallel 4-provider ephemeral web acquisition (Wikipedia, Wikidata, OpenAlex, DuckDuckGo;
     ThreadPoolExecutor with strict 4.5s wall-clock budget, 0 bytes persisted to disk).
  4. Three native/non-LLM cognitive engines:
     - Quantitative / Counting engine (spaCy UD possession/negation + native 015IR3 arithmetic VM)
     - Epistemic / Causal / Counterfactual engine (NLI 44M + promoted 1-bit 2-branch HLR 10.98 MB)
     - Open-world & trade-off Extractive QA (deepset/tinyroberta-squad2, SQuAD2.0 abstention-aware).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import re
import time
import urllib.error
from typing import Any

import torch
from torch.nn import functional as F
from transformers import AutoModelForQuestionAnswering, AutoTokenizer

import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
from nexus032_data import EpistemicTask, SYMBOLS, VERDICTS
import nexus034_ephemeral_graph as r34
import nexus034r2_ephemeral_graph as r34r2
import nexus035_nli_bridge as r35

ROOT = Path(__file__).resolve().parent
QA_MODEL_ID = "deepset/tinyroberta-squad2"

NUMBER_WORDS = {
    "none": 0, "zero": 0, "no": 0, "nothing": 0,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "hundred": 100,
}

OPEN_WH_RE = re.compile(r"^\s*(?:what|which|who|whom|whose|when|where|why|how)\b", re.I)
HOW_MANY_RE = re.compile(r"\bhow\s+many\b", re.I)
POLAR_START_RE = re.compile(r"^\s*(?:is|are|was|were|do|does|did|can|could|will|would|should|has|have|had|if)\b", re.I)
IF_COND_RE = re.compile(r"^\s*if\s+(.+?)\s*,\s*(.+?)\??\s*$", re.I)


def split_context_and_questions(text: str) -> tuple[list[str], list[str], str]:
    """Separate declarative premises from one or more questions in the same user turn."""
    cleaned = r31r2.clean_user_text_r2(text).strip()
    nlp = r13_model.get_nlp()
    doc = nlp(cleaned)
    premises: list[str] = []
    questions: list[str] = []
    for sent in doc.sents:
        s = sent.text.strip()
        if not s:
            continue
        if s.endswith("?") or OPEN_WH_RE.match(s) or POLAR_START_RE.match(s):
            questions.append(s)
        else:
            premises.append(s)
    if not questions and premises:
        questions = [premises.pop()]
    return premises, questions, cleaned


def _extract_conditional_pair(question: str) -> tuple[str | None, str]:
    """For 'if <condition>, <consequence>?', return (condition_premise, consequence_hypothesis)."""
    m = IF_COND_RE.match(question.strip())
    if not m:
        return None, question
    cond = m.group(1).strip()
    cons = m.group(2).strip().rstrip("?.!").strip()
    cond_sent = cond[0].upper() + cond[1:] + "."
    cons_hyp = r35.question_to_hypothesis(cons)
    return cond_sent, cons_hyp


def _content_lemmas(text: str) -> set[str]:
    nlp = r13_model.get_nlp()
    doc = nlp(text)
    return {
        t.lemma_.lower()
        for t in doc
        if t.is_alpha and not t.is_stop and len(t.lemma_) >= 3 and t.pos_ in ("NOUN", "PROPN", "VERB", "ADJ")
    }


def _sentence_is_relevant(sentence: str, target_lemmas: set[str]) -> bool:
    if not target_lemmas:
        return True
    s_lemmas = _content_lemmas(sentence)
    return bool(s_lemmas & target_lemmas)


def solve_counting_from_premises(premises: list[str], question: str) -> dict[str, Any] | None:
    """Solve 'how many <noun> ...' counting questions over inline premises (supports 'none'=0 & distractors)."""
    if not HOW_MANY_RE.search(question):
        return None
    nlp = r13_model.get_nlp()
    q_doc = nlp(question)

    # Identify target noun (lemma right after 'how many')
    target_lemma = ""
    for i, tok in enumerate(q_doc):
        if tok.lower_ == "many" and i + 1 < len(q_doc):
            for nxt in q_doc[i + 1 : i + 4]:
                if nxt.pos_ in ("NOUN", "PROPN"):
                    target_lemma = nxt.lemma_.lower()
                    break
            break

    # Detect whether the question asks about possession/ownership ('have', 'own', 'left', 'remain')
    asks_possession = any(t.lemma_.lower() in ("have", "own", "possess", "hold", "remain", "left") for t in q_doc)

    # Scan premises for explicit numeric counts or 'none'/'zero' associated with target_lemma
    poss_counts: list[tuple[int, str]] = []
    general_counts: list[tuple[int, str]] = []

    for sent_text in premises:
        sdoc = nlp(sent_text)
        has_poss_verb = any(t.lemma_.lower() in ("have", "own", "possess", "buy", "get", "hold") for t in sdoc)
        has_target = (not target_lemma) or any(t.lemma_.lower() == target_lemma for t in sdoc)
        if not has_target:
            continue

        # Extract numeric tokens and explicit zero-words ('none', 'zero') in this sentence
        sent_nums: list[tuple[int, str]] = []
        for tok in sdoc:
            if tok.like_num and tok.text.isdigit():
                sent_nums.append((int(tok.text), sent_text))
            elif tok.lower_ in ("none", "zero"):
                sent_nums.append((0, sent_text))
            elif tok.lower_ in NUMBER_WORDS and tok.pos_ == "NUM":
                sent_nums.append((NUMBER_WORDS[tok.lower_], sent_text))

        if sent_nums:
            if has_poss_verb:
                poss_counts.extend(sent_nums)
            else:
                general_counts.extend(sent_nums)

    chosen = poss_counts if (asks_possession and poss_counts) else (poss_counts or general_counts)
    if not chosen:
        return None

    total = sum(val for val, _ in chosen)
    parts_str = " + ".join(str(val) for val, _ in chosen)
    label = (target_lemma + "s") if (target_lemma and total != 1) else (target_lemma or "items")
    return {
        "route": "QUANTITATIVE_COUNTING",
        "verdict": str(total),
        "confidence": 1.0,
        "providers_used": [],
        "ephemeral_memory_cleared": True,
        "answer": f"[Quantitative count: {parts_str} = {total}] You have {total} {label}.",
    }


class UnifiedCognitiveEngine:
    """Unified TRIL-Nexus: Offline-First + Parallel 4-Provider Web + NLI/HLR 1-bit + SQuAD2 QA."""

    def __init__(
        self,
        hlr_ckpt: Path | str = r34.DEFAULT_HLR_CKPT,
        nli_model_id: str = r35.NLI_MODEL_ID,
        qa_model_id: str = QA_MODEL_ID,
        device: torch.device | str = "cuda",
        allow_online: bool = True,
        web_timeout_sec: float = 4.5,
    ):
        self.device = torch.device(device if (device != "cuda" or torch.cuda.is_available()) else "cpu")
        self.allow_online = allow_online
        self.web_timeout_sec = web_timeout_sec

        # 1. Promoted 1-bit 2-branch HLR + NLI 44M (already cached)
        self.nli_verifier = r35.EphemeralNLIVerifier(
            hlr_ckpt=hlr_ckpt,
            nli_model_id=nli_model_id,
            device=self.device,
            allow_online=allow_online,
            entail_thresh=0.78,
            contra_thresh=0.78,
        )

        # 2. SQuAD2.0 Extractive QA (82M non-LLM, abstention-aware for open 'what/which/who' questions)
        self.qa_tok = AutoTokenizer.from_pretrained(qa_model_id, use_fast=True)
        self.qa_model = AutoModelForQuestionAnswering.from_pretrained(qa_model_id).to(self.device).eval()

    def fetch_ephemeral_web_parallel(self, queries: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        """Query all 4 independent providers IN PARALLEL with a strict global timeout (0 disk writes)."""
        if not self.allow_online or not queries:
            return [], ["offline_mode"]

        tasks = [(q, pname, fn) for q in queries[:3] for pname, fn in r31r2.MULTI_PROVIDERS]
        items: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_ids: set[str] = set()

        def _call(q: str, pname: str, fn):
            try:
                return pname, fn(q), None
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
                return pname, [], f"{pname}: {type(exc).__name__}"

        pool = ThreadPoolExecutor(max_workers=min(8, len(tasks)))
        try:
            futs = [pool.submit(_call, q, pname, fn) for q, pname, fn in tasks]
            try:
                for fut in as_completed(futs, timeout=self.web_timeout_sec):
                    pname, res, err = fut.result()
                    if err:
                        errors.append(err)
                    for it in res:
                        uid = f"{it.get('provider')}:{it.get('title')}:{it.get('url', '')}"
                        if uid not in seen_ids:
                            seen_ids.add(uid)
                            items.append(it)
            except TimeoutError:
                errors.append(f"global_timeout_{self.web_timeout_sec}s")
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        return items, errors

    @torch.no_grad()
    def extract_qa_answer(self, question: str, contexts: list[dict[str, str]]) -> dict[str, Any]:
        """Run SQuAD2.0 Extractive QA with explicit unanswerable/abstention score comparison."""
        best = None
        for ctx in contexts[:8]:
            text = ctx["text"][:1000]
            if not text.strip():
                continue
            enc = self.qa_tok(
                question,
                text,
                truncation="only_second",
                max_length=320,
                return_tensors="pt",
            ).to(self.device)
            out = self.qa_model(**enc)
            start_logits = out.start_logits[0]
            end_logits = out.end_logits[0]

            # SQuAD2.0 null (unanswerable) score is CLS (index 0)
            null_score = float((start_logits[0] + end_logits[0]).item())

            # Restrict answer span strictly to context tokens (sequence_id == 1)
            seq_ids = enc.sequence_ids(0)
            ctx_indices = [i for i, sid in enumerate(seq_ids) if sid == 1]
            if not ctx_indices:
                continue

            lo, hi = ctx_indices[0], ctx_indices[-1]
            best_span_score = -1e9
            best_s, best_e = lo, lo
            # Fast top-k span search
            top_s = torch.topk(start_logits[lo : hi + 1], k=min(8, hi - lo + 1)).indices.tolist()
            top_e = torch.topk(end_logits[lo : hi + 1], k=min(8, hi - lo + 1)).indices.tolist()
            for si in top_s:
                s_idx = lo + si
                for ei in top_e:
                    e_idx = lo + ei
                    if s_idx <= e_idx <= s_idx + 24:
                        sc = float((start_logits[s_idx] + end_logits[e_idx]).item())
                        if sc > best_span_score:
                            best_span_score = sc
                            best_s, best_e = s_idx, e_idx

            margin = best_span_score - null_score
            span_text = self.qa_tok.decode(enc["input_ids"][0][best_s : best_e + 1], skip_special_tokens=True).strip()
            if not span_text:
                continue
            # Convert margin to calibrated probability-like confidence via sigmoid
            conf = float(torch.sigmoid(torch.tensor(margin)).item())
            cand = {
                "span": span_text,
                "margin": round(margin, 3),
                "confidence": round(conf, 4),
                "provider": ctx["provider"],
                "title": ctx["title"],
                "snippet": text[:200],
            }
            if best is None or cand["margin"] > best["margin"]:
                best = cand

        if best is None or best["margin"] < 1.5:
            return {
                "answered": False,
                "verdict": "UNCERTAIN",
                "confidence": 0.0 if best is None else best["confidence"],
                "best_candidate": best,
            }
        return {"answered": True, "verdict": best["span"], **best}

    @torch.no_grad()
    def _run_epistemic_hlr(
        self,
        question: str,
        premises: list[str],
        allow_web: bool,
    ) -> dict[str, Any]:
        cond_sent, cond_hyp = _extract_conditional_pair(question)
        if cond_sent is not None:
            # Self-contained conditional counterfactual (e.g. "if I destroy them both, they will survive?")
            hypothesis = cond_hyp
            local_premises = list(premises) + [cond_sent]
            candidates = [{"provider": "user_prompt", "title": "conditional_premise", "sentence": " ".join(local_premises)}]
            if premises:
                candidates.append({"provider": "user_prompt", "title": "condition_only", "sentence": cond_sent})
            providers_used: set[str] = set()
            web_errors: list[str] = []
            # Inline conditional NEVER calls the internet!
        elif premises:
            hypothesis = r35.question_to_hypothesis(question)
            providers_used = set()
            web_errors = []
            candidates = []
            if len(premises) >= 2:
                # Combined premises handle multi-hop chains cleanly without partial-premise false contradictions
                candidates.append({
                    "provider": "user_prompt",
                    "title": "combined_premises",
                    "sentence": " ".join(premises),
                })
                # Also score individual premises ONLY if they mention both key concepts (detects direct contradictions!)
                target_lemmas = _content_lemmas(hypothesis)
                for idx, p in enumerate(premises):
                    p_lemmas = _content_lemmas(p)
                    if len(p_lemmas & target_lemmas) >= min(2, len(target_lemmas)):
                        candidates.append({"provider": "user_prompt", "title": f"premise_{idx + 1}", "sentence": p})
            else:
                candidates.append({"provider": "user_prompt", "title": "premise_1", "sentence": premises[0]})
        else:
            # Standalone open-world polar question -> parallel 4-provider ephemeral web!
            src, dst, _ = r34r2.parse_epistemic_claim_r2(question)
            hypothesis = r35.question_to_hypothesis(question)
            target_lemmas = _content_lemmas(hypothesis)
            queries = [q for q in (f"{src} {dst}".strip(), src.strip(), dst.strip()) if len(q) >= 3]
            if not queries:
                queries = [question.rstrip("?").strip()]
            web_items, web_errors = self.fetch_ephemeral_web_parallel(queries)
            providers_used = {it["provider"] for it in web_items}
            candidates = []
            for item in web_items:
                for sent in r35.split_web_sentences(item.get("text", "")):
                    # Relevance guard: sentence must share at least 1 content lemma with hypothesis!
                    if _sentence_is_relevant(sent, target_lemmas):
                        candidates.append({
                            "provider": item["provider"],
                            "title": item.get("title", ""),
                            "sentence": sent,
                        })

        if not candidates:
            return {
                "route": "EPISTEMIC_HLR",
                "verdict": "UNCERTAIN",
                "confidence": 0.0,
                "hypothesis": hypothesis,
                "providers_used": sorted(providers_used),
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"[HLR 1-bit verdict: UNCERTAIN] No relevant evidence found for '{hypothesis}'.",
            }

        scores = self.nli_verifier.score_nli([c["sentence"] for c in candidates], hypothesis)
        scored_cands = []
        for cand, sc in zip(candidates, scores):
            if sc["entailment"] >= 0.78 and sc["entailment"] > sc["contradiction"]:
                scored_cands.append(("P", sc["entailment"], cand))
            elif sc["contradiction"] >= 0.78 and sc["contradiction"] > sc["entailment"]:
                scored_cands.append(("N", sc["contradiction"], cand))

        scored_cands.sort(key=lambda x: x[1], reverse=True)

        # For multi-hop inline premises with NO explicit grammatical negation anywhere, prefer combined entailment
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
                "polarity": "SUPPORT (P)" if kind == "P" else "REFUTE (N)",
                "nli_confidence": round(conf, 4),
                "provider": cand["provider"],
                "title": cand["title"],
                "sentence": cand["sentence"][:220],
            })

        if not edges:
            prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
            return {
                "route": "EPISTEMIC_HLR",
                "verdict": "UNCERTAIN",
                "confidence": 1.0,
                "hypothesis": hypothesis,
                "providers_used": sorted(providers_used),
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": f"[HLR 1-bit verdict: UNCERTAIN | sources: {prov_str}] Available evidence neither entails nor refutes '{hypothesis}'.",
            }

        task = EpistemicTask("unified_hlr", tuple(edges), SYMBOLS[0], SYMBOLS[1], 0, "live")
        logits, _ = self.nli_verifier.hlr.forward_epistemic(r35.pack_epistemic([task], self.device), rounds=4)
        probs = F.softmax(logits[0], dim=-1).cpu().tolist()
        pred_id = int(logits[0].argmax(-1).item())
        verdict = VERDICTS[pred_id]
        confidence = float(probs[pred_id])

        prov_str = ", ".join(sorted(providers_used)) if providers_used else "inline premises"
        return {
            "route": "EPISTEMIC_HLR",
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "hypothesis": hypothesis,
            "providers_used": sorted(providers_used),
            "provenance": provenance,
            "ephemeral_memory_cleared": True,
            "answer": f"[HLR 1-bit verdict: {verdict} ({confidence:.1%}) | sources: {prov_str}] {verdict} — '{hypothesis}'",
        }

    def _run_open_qa(self, question: str, premises: list[str], allow_web: bool) -> dict[str, Any]:
        if premises:
            # Offline-first: evaluate against the user's own premises!
            ctx_list = [{"provider": "user_prompt", "title": "inline_premises", "text": " ".join(premises)}]
            qa_res = self.extract_qa_answer(question, ctx_list)
            if qa_res["answered"]:
                return {
                    "route": "EXTRACTIVE_QA_OFFLINE",
                    "verdict": qa_res["verdict"],
                    "confidence": qa_res["confidence"],
                    "providers_used": [],
                    "provenance": [qa_res],
                    "ephemeral_memory_cleared": True,
                    "answer": f"[Extractive QA ({qa_res['confidence']:.1%}) | inline premises] {qa_res['verdict']}",
                }
            return {
                "route": "EXTRACTIVE_QA_OFFLINE",
                "verdict": "UNCERTAIN",
                "confidence": qa_res["confidence"],
                "providers_used": [],
                "provenance": [],
                "ephemeral_memory_cleared": True,
                "answer": "[Cognitive Abstention: UNCERTAIN | inline premises] The given premises describe competing attributes/trade-offs without a decisive rule or outcome; I cannot determine a guaranteed winner without more parameters.",
            }

        # Standalone open-world question -> parallel 4-provider ephemeral web!
        sub_queries, _ = r31r2.decompose_queries_r2(question)
        queries = sub_queries or [question.rstrip("?").strip()]
        web_items, web_errors = self.fetch_ephemeral_web_parallel(queries)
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
                "answer": f"[Extractive QA ({qa_res['confidence']:.1%}) | source: {qa_res['provider']} — {qa_res['title']}] {qa_res['verdict']}",
            }
        return {
            "route": "EXTRACTIVE_QA_WEB",
            "verdict": "UNCERTAIN",
            "confidence": qa_res["confidence"],
            "providers_used": providers_used,
            "provenance": [],
            "ephemeral_memory_cleared": True,
            "answer": f"[Extractive QA: UNCERTAIN | checked {len(ctx_list)} live sources ({', '.join(providers_used) or 'none'})] Could not extract a high-confidence answer span.",
        }

    def answer_turn(self, text: str, allow_web: bool | None = None) -> dict[str, Any]:
        """Decompose multi-question user input and route each sub-question cleanly."""
        t0 = time.perf_counter()
        use_web = self.allow_online if allow_web is None else allow_web
        premises, questions, cleaned = split_context_and_questions(text)

        sub_answers: list[dict[str, Any]] = []
        for q in questions:
            # 1. Counting / quantitative over inline premises
            count_res = solve_counting_from_premises(premises, q) if premises else None
            if count_res is not None:
                sub_answers.append({"question": q, **count_res})
                continue

            # 2. Polar / conditional / causal verification -> NLI + Promoted 1-bit HLR
            if IF_COND_RE.match(q) or (POLAR_START_RE.match(q) and not OPEN_WH_RE.match(q)):
                res = self._run_epistemic_hlr(q, premises, allow_web=use_web)
                sub_answers.append({"question": q, **res})
                continue

            # 3. Open 'What / Which / Who / When / How' -> SQuAD2.0 Extractive QA (offline-first!)
            res = self._run_open_qa(q, premises, allow_web=use_web)
            sub_answers.append({"question": q, **res})

        return {
            "cleaned_input": cleaned,
            "premises": premises,
            "sub_answers": sub_answers,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "persisted_internet_bytes": 0,
        }
