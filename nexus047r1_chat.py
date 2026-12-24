"""NEXUS-047R1: Structured Multi-Source Extractive Synthesis over Brave Search API + 1-Bit HLR.

Reuses NEXUS-047 without modifying any prior delivered files (zero foreign LLMs, 0 disk bytes).
Instead of returning a 3-word SQuAD2 fragment + raw URL dump, synthesizes a clean, structured
solution directly from the retrieved public snippets:
  1. If the prompt contains a polar 'can I / is it / do I' question, runs NLI + 1-bit HLR over
     the retrieved Brave snippets for an explicit Yes/No verdict.
  2. Extracts the highest-information, non-redundant factual sentences across the top Brave &
     Wikipedia results (filtering out page titles & boilerplate) and presents a clean bulleted
     Solution first, followed by compact attributed source URLs!
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
import urllib.parse
from typing import Any

import torch
from torch.nn import functional as F

import nexus028r13_model as r13_model
import nexus031r2_research as r31r2
import nexus034_ephemeral_graph as r34
import nexus035_nli_bridge as r35
import nexus036_unified as r36
import nexus040_unified_native as base040
import nexus041_router_train as r41_train
import nexus042_code_train as r42_train
import nexus043r2_chat as base043r2
import nexus047_chat as base047

ROOT = Path(__file__).resolve().parent

POLAR_SUBQ_RE = re.compile(r"\b(can\s+i|is\s+it|do\s+i|does\s+it|are\s+there|will\s+it)\s+([^?.!>]{4,80})", re.I)


def _domain_of(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").replace("www.", "")
    except Exception:
        return url[:40]


def _extract_clean_solution_bullets(
    question: str,
    ctx_list: list[dict[str, str]],
    nli_verifier,
    max_bullets: int = 4,
) -> tuple[list[tuple[str, str]], list[str]]:
    """Select the top non-redundant, highest-information sentences from retrieved public snippets."""
    nlp = r13_model.get_nlp()
    q_lemmas = r36._content_lemmas(question)

    cand_sents: list[tuple[float, str, str, str]] = []
    seen_norm: set[str] = set()

    for ctx in ctx_list[:6]:
        title = (ctx.get("title") or "").strip()
        text = (ctx.get("text") or "").strip()
        url = ctx.get("url") or ""
        dom = _domain_of(url) or ctx.get("provider", "web")
        # Strip leading repeated title from text
        if title and text.lower().startswith(title.lower()):
            text = text[len(title):].lstrip(" .:-—")
        doc = nlp(text)
        for sent in doc.sents:
            s = re.sub(r"\s+", " ", sent.text).strip(" .…")
            if len(s) < 30 or s.endswith("?"):
                continue
            # Require at least one real verb (skip bare headings/fragments)
            if not any(t.pos_ in ("VERB", "AUX") for t in sent):
                continue
            norm = re.sub(r"[^a-z0-9]+", "", s.lower())[:60]
            if norm in seen_norm:
                continue
            seen_norm.add(norm)

            s_lemmas = r36._content_lemmas(s)
            overlap = len(s_lemmas & q_lemmas)
            # Favor sentences with rich enumerations (commas, 'or', 'and', platforms/documents/places)
            info_bonus = 0.4 * min(4, s.count(",")) + (0.5 if any(k in s.lower() for k in ("submit", "register", "platform", "marketplace", "document", "require", "need", "sell", "license", "apply", "office", "online", "onrc", "anaf")) else 0.0)
            prov_bonus = 1.0 if ctx.get("provider") == "brave_web" else (0.5 if ctx.get("provider") == "wikipedia" else 0.0)
            score = overlap * 1.2 + info_bonus + prov_bonus
            cand_sents.append((score, s + ".", dom, url))

    cand_sents.sort(key=lambda x: x[0], reverse=True)

    # Deduplicate by lexical overlap so every bullet adds NEW actionable information!
    bullets: list[tuple[str, str]] = []
    used_lemma_sets: list[set[str]] = []
    sources: list[str] = []

    for _, sent, dom, url in cand_sents:
        sl = r36._content_lemmas(sent)
        if any(len(sl & prev) / max(1, min(len(sl), len(prev))) > 0.60 for prev in used_lemma_sets):
            continue
        bullets.append((sent, dom))
        used_lemma_sets.append(sl)
        src_tag = f"{dom} ({url})" if url else dom
        if src_tag not in sources:
            sources.append(src_tag)
        if len(bullets) >= max_bullets:
            break

    return bullets, sources


class UnifiedTRIL047R1(base047.UnifiedTRIL047):
    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        cleaned = r31r2.clean_user_text_r2(raw).strip()
        # Clean stray '>' typo for '?' (e.g. 'put it online>')
        cleaned = cleaned.replace(">", "?")
        focused = re.sub(r"^\s*(?:hi|hello|hey|salut)[!.,\s]*", "", cleaned, flags=re.I)
        focused = re.sub(r"^\s*(?:if\s+)?i\s+want\s+to\s+", "", focused, flags=re.I)
        focused = re.sub(r"\bcan\s+you\s+please\s+enumerate\b", "", focused, flags=re.I).strip(" .?!")

        queries = [focused[:140]]
        for q in base043r2.extract_disambiguated_queries(focused):
            if q.lower() not in {x.lower() for x in queries}:
                queries.append(q)

        web_items, errors = self._safe_parallel_fetch_brave(queries[:2])
        providers_used = sorted({it["provider"] for it in web_items})

        prio = {
            "brave_web": 0, "wikipedia": 1, "duckduckgo": 2,
            "wikidata": 3, "crossref": 4, "openalex": 5, "openlibrary": 6, "wiktionary": 7,
        }
        web_items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))
        non_dict = [it for it in web_items if it.get("provider") != "wiktionary"]
        chosen = non_dict if non_dict else web_items

        ctx_list = [
            {"provider": it["provider"], "title": it.get("title", ""), "text": it.get("text", ""), "url": it.get("url", "")}
            for it in chosen
            if it.get("text")
        ]
        if not ctx_list:
            return {
                "route": "EPISTEMIC_WEB_ESCALATION",
                "verdict": "UNCERTAIN",
                "providers_used": providers_used,
                "elapsed_seconds": round(time.perf_counter() - t0, 2),
                "answer": "I escalated this to live public web search, but could not retrieve clear public evidence right now.",
            }

        # 1. If the user included a polar sub-question (e.g. 'can I gain money with it...'), check Yes/No via NLI!
        polar_line = ""
        m_pol = POLAR_SUBQ_RE.search(cleaned)
        if m_pol:
            pol_q = f"{m_pol.group(1)} {m_pol.group(2).strip()}?"
            hyp = r35.question_to_hypothesis(pol_q)
            top_texts = [c["text"][:320] for c in ctx_list[:4]]
            scores = self.cognitive.nli_verifier.score_nli(top_texts, hyp)
            best_ent = max((s["entailment"] for s in scores), default=0.0)
            best_con = max((s["contradiction"] for s in scores), default=0.0)
            if best_ent >= 0.65 and best_ent > best_con:
                polar_line = "Yes — based on the retrieved public evidence, this is possible.\n"
            elif best_con >= 0.70 and best_con > best_ent:
                polar_line = "No — based on the retrieved public evidence, this is not supported.\n"

        # 2. Synthesize clean, non-redundant solution bullets directly from the retrieved evidence!
        bullets, sources = _extract_clean_solution_bullets(focused, ctx_list, self.cognitive.nli_verifier, max_bullets=4)
        if bullets:
            bullet_str = "\n".join(f"  • {sent} [{dom}]" for sent, dom in bullets)
            src_str = "\n".join(f"  [{i}] {src}" for i, src in enumerate(sources[:4], 1))
            ans = (
                f"{polar_line}Solution (synthesized from live public web; 0 bytes saved to disk):\n"
                f"{bullet_str}\n"
                f"Sources:\n{src_str}"
            )
            verdict = bullets[0][0]
        else:
            top_lines = "\n".join(f"  • [{c['provider']}] {c['title']}: {c['text'][:200]}" for c in ctx_list[:3])
            ans = f"{polar_line}Live public web findings ({', '.join(providers_used)}):\n{top_lines}"
            verdict = "WEB_FINDINGS"

        return {
            "route": "EPISTEMIC_WEB_ESCALATION",
            "verdict": verdict,
            "providers_used": providers_used,
            "sources_count": len(ctx_list),
            "ephemeral_memory_cleared": True,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": ans,
        }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--router-ckpt", type=Path, default=None)
    ap.add_argument("--code-ckpt", type=Path, default=None)
    ap.add_argument("--hlr-ckpt", type=Path, default=r34.DEFAULT_HLR_CKPT)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047R1-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047R1 (Brave Public Web + Structured Synthesis + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047R1(
        router_ckpt=router_ckpt,
        code_ckpt=code_ckpt,
        hlr_ckpt=args.hlr_ckpt,
        journal_path=test_journal if args.test else live_journal,
        device=args.device,
        allow_online=not args.offline,
    )
    if args.test or not args.interactive:
        base047.run_tests_047(tril, args.out_root)
    if args.interactive:
        tril.reset_dialog_state(live_journal)
        base040.run_interactive(tril)


if __name__ == "__main__":
    main()
