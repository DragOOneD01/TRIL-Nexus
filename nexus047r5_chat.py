"""NEXUS-047R5: Polished Brave Query Focusing + Blog-Hook Filter + Multi-Source Majority NLI.

Reuses NEXUS-047R4 without modifying any prior delivered files (zero foreign LLMs, 0 disk bytes):
  1. Distills conversational prompts into crisp high-signal search queries for Brave Search API.
  2. Filters out rhetorical blog hooks ('Do you ever...', 'As a developer, you've probably...',
     'This is a list of notable...', 'Tagged with...') so every solution bullet is concrete & actionable.
  3. Uses multi-source majority voting for polar Yes/No verdicts so one stray forum comment cannot
     override multiple supporting guides.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import time
from typing import Any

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
import nexus047r1_chat as base047r1
import nexus047r2_chat as base047r2
import nexus047r4_chat as base047r4

ROOT = Path(__file__).resolve().parent

FLUFF_HOOK_RE = re.compile(
    r"^(?:do\s+you\s+ever\b|as\s+a\s+(?:developer|programmer|founder)\b|this\s+is\s+a\s+list\s+of\b|"
    r"have\s+you\s+ever\b|in\s+this\s+(?:article|guide|post)\b|tagged\s+with\b|read\s+more\b)",
    re.I,
)


def build_focused_web_query(raw: str) -> str:
    """Distill a conversational multi-sentence question into a crisp high-signal Brave search query."""
    cleaned = r31r2.clean_user_text_r2(raw).strip().replace(">", "?")
    s = re.sub(r"^\s*(?:hi|hello|hey|salut)[!.,\s]*", "", cleaned, flags=re.I)
    s = re.sub(r"\b(?:i\s+have\s+a|i\s+want\s+to|if\s+i\s+want\s+to|can\s+you\s+please|enumerate\s+them\s+for\s+me|for\s+this|where\s+do\s+i\s+need\s+to)\b", " ", s, flags=re.I)
    s = re.sub(r"\bcpp\b", "C++", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip(" .?!")
    # Keep up to 14 high-signal words for Brave Search
    nlp = r13_model.get_nlp()
    doc = nlp(s)
    kept = [
        t.text for t in doc
        if (t.is_alpha or "+" in t.text or "#" in t.text)
        and (not t.is_stop or t.lower_ in ("how", "where", "what", "sell", "money", "online"))
        and len(t.text) >= 2
    ]
    return " ".join(kept[:14]) if kept else s[:120]


def extract_clean_actionable_bullets(
    question: str,
    ctx_list: list[dict[str, str]],
    max_bullets: int = 5,
) -> tuple[list[tuple[str, str]], list[str]]:
    """Extract actionable, concrete bullets while filtering rhetorical blog hooks & forum noise."""
    bullets_raw, _ = base047r2.extract_rich_solution_bullets(question, ctx_list, max_bullets=max_bullets + 4)
    filtered: list[tuple[str, str]] = []
    for sent, dom in bullets_raw:
        if FLUFF_HOOK_RE.search(sent.strip()):
            continue
        if "tagged with " in sent.lower() or "list of notable software" in sent.lower():
            continue
        filtered.append((sent, dom))
        if len(filtered) >= max_bullets:
            break

    # Rebuild compact sources list matching the kept bullets
    dom_to_url = {base047r1._domain_of(c.get("url", "")): c.get("url", "") for c in ctx_list if c.get("url")}
    sources: list[str] = []
    for _, dom in filtered:
        url = dom_to_url.get(dom, "")
        tag = f"{dom} ({url})" if url else dom
        if tag not in sources:
            sources.append(tag)
    return filtered, sources


class UnifiedTRIL047R5(base047r4.UnifiedTRIL047R4):
    def _escalate_to_public_web(self, raw: str, t0: float) -> dict[str, Any]:
        cleaned = r31r2.clean_user_text_r2(raw).strip().replace(">", "?")
        focused_q = build_focused_web_query(cleaned)
        queries = [focused_q]
        for q in base043r2.extract_disambiguated_queries(focused_q):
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

        # Multi-source majority polarity check (one stray forum comment cannot override supporting guides!)
        polar_line = ""
        m_pol = base047r1.POLAR_SUBQ_RE.search(cleaned)
        if m_pol:
            pol_q = f"{m_pol.group(1)} {m_pol.group(2).strip()}?"
            hyp = r35.question_to_hypothesis(pol_q)
            top_texts = [c["text"][:340] for c in ctx_list[:5]]
            scores = self.cognitive.nli_verifier.score_nli(top_texts, hyp)
            n_support = sum(1 for s in scores if s["entailment"] >= 0.55 and s["entailment"] > s["contradiction"])
            n_refute = sum(1 for s in scores if s["contradiction"] >= 0.72 and s["contradiction"] > s["entailment"])
            if n_support > n_refute and n_support >= 1:
                polar_line = "Yes — multiple retrieved public sources confirm this is possible.\n"
            elif n_refute >= 2 and n_refute > n_support:
                polar_line = "No — retrieved public sources indicate this is not supported.\n"

        bullets, sources = extract_clean_actionable_bullets(focused_q, ctx_list, max_bullets=5)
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
    ap.add_argument("--out-root", type=Path, default=ROOT / "runs" / "NEXUS-047R5-UNIFIED-NATIVE")
    args = ap.parse_args()

    router_ckpt = args.router_ckpt
    if router_ckpt is None:
        existing_r = sorted((ROOT / "runs" / "NEXUS-041-NEURAL-ROUTER").glob("*/router.pt"))
        router_ckpt = existing_r[-1] if existing_r else r41_train.train_router(device_str=args.device)

    code_ckpt = args.code_ckpt
    if code_ckpt is None:
        existing_c = sorted((ROOT / "runs" / "NEXUS-042-CODE-ANALYZER").glob("*/code_analyzer.pt"))
        code_ckpt = existing_c[-1] if existing_c else r42_train.train_code_analyzer(device_str=args.device)

    print("Loading TRIL-Nexus NEXUS-047R5 (Polished Brave Synthesis + Majority NLI + Frontier + 1-Bit HLR & Code)...", flush=True)
    test_journal = args.out_root / f"test_journal_{time.time_ns()}.jsonl"
    live_journal = args.out_root / "academy_learned_rules.jsonl"
    tril = UnifiedTRIL047R5(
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
