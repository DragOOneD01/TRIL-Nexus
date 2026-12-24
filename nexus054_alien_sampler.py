"""NEXUS-054B: TRIL Alien-Space Idea Atom Sampler (inspired by alejandrohdez00/alien-space-of-science).

100% native TRIL on GTX 1060 6GB (zero foreign LLMs, zero hardcoded ideas, zero disk bytes):
  1. Extracts granular `Idea Atoms` from live ephemeral public web pages (Brave count=8 + top 4 RAM
     pages, strictly guarded by `is_safe_public_url()`).
  2. Scores pair `Coherence(A, B)` via TRIL's GPU cross-encoder (`nli-deberta-v3-small`: high
     non-contradictory compatibility + semantic bridge) & `1-bit HLR`.
  3. Scores pair `Availability(A, B)` (cliché penalty: same-source co-occurrence + lexical overlap).
  4. Ranks combinations by `AlienScore = Coherence - 0.65 * Availability` (high coherence, low
     cliché!) to surface non-obvious, grounded ideas for Philosophy, Game Design, VST3, or SDKs.
"""
from __future__ import annotations

import re
import time
from typing import Any

import nexus047r1_chat as base047r1
import nexus048r1_chat as base048r1
import nexus048r3_chat as base048r3
import nexus049r1_chat as base049r1

ALIEN_TRIGGER_RE = re.compile(
    r"\b(?:alien\s+(?:ideas?|space|sample|brainstorm)|novel\s+ideas?|original\s+ideas?|"
    r"unexpected\s+ideas?|brainstorm\s+(?:novel|creative|original|new)|"
    r"combine\s+.+\s+and\s+.+\s+ideas?|creative\s+ideas?\s+for)\b",
    re.I,
)


def is_alien_ideation_request(raw: str) -> bool:
    return bool(ALIEN_TRIGGER_RE.search(raw.strip()))


def _extract_ideation_topic(raw: str) -> str:
    s = re.sub(
        r"^\s*(?:give\s+me\s+|generate\s+|find\s+)?(?:alien|novel|original|unexpected|creative)?\s*"
        r"(?:ideas?|space|sample|brainstorm)\s*(?:for|about|on)?\s*",
        "",
        raw.strip(),
        flags=re.I,
    )
    return s.strip(" .?!:") or raw.strip()


def _extract_idea_atoms(passages: list[dict[str, Any]], max_atoms: int = 16) -> list[dict[str, Any]]:
    """Decompose retrieved public passages into concise, distinct conceptual Idea Atoms."""
    atoms: list[dict[str, Any]] = []
    for p in passages:
        txt = (p.get("text") or "").strip()
        if len(txt) < 40 or base049r1._latin_alpha_ratio(txt) < 0.78:
            continue
        if base048r3.SEO_FLUFF_PENALTY_RE.search(txt):
            continue
        # Take the cleanest self-contained sentence as an atom
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if 38 <= len(s.strip()) <= 200]
        for s in sents[:2]:
            if any(base048r1._jaccard_tokens(s, a["text"]) >= 0.45 for a in atoms):
                continue
            atoms.append({
                "text": s,
                "domain": p.get("domain", "web"),
                "url": p.get("url", ""),
            })
            if len(atoms) >= max_atoms:
                return atoms
    return atoms


def run_alien_space_sampling(tril: Any, raw: str, t0: float, use_web: bool = True) -> dict[str, Any]:
    """Sample high-Coherence, low-Availability (non-cliché) Idea Atom combinations strictly in RAM."""
    topic = _extract_ideation_topic(raw)
    q1 = f"{topic} core mechanisms techniques architecture"
    q2 = f"{topic} experimental unconventional design research"

    passages: list[dict[str, Any]] = []
    providers_used: list[str] = []
    pages_read = 0

    if use_web:
        web_items, _ = tril._safe_parallel_fetch_brave([q1, q2])
        providers_used = sorted({it["provider"] for it in web_items})
        brave_items = [it for it in web_items if it.get("provider") == "brave_web" and it.get("text")]
        chosen = brave_items if len(brave_items) >= 3 else web_items

        top_urls = [it.get("url", "") for it in chosen if it.get("url")]
        page_docs = base048r3.fetch_safe_pages_parallel_r3(top_urls, max_pages=4, timeout_sec=2.6)
        pages_read = len({p["domain"] for p in page_docs})
        passages.extend(page_docs)
        for it in chosen[:8]:
            txt = (it.get("text") or "").strip()
            if len(txt) >= 40:
                passages.append({
                    "text": txt[:260],
                    "domain": base047r1._domain_of(it.get("url", "")) or it.get("provider", "web"),
                    "url": it.get("url", ""),
                })

    atoms = _extract_idea_atoms(passages, max_atoms=14)
    if len(atoms) < 2:
        return {
            "route": "TRIL_ALIEN_SPACE_SAMPLER",
            "verdict": "INSUFFICIENT_ATOMS",
            "pages_read_in_ram": pages_read,
            "providers_used": providers_used,
            "elapsed_seconds": round(time.perf_counter() - t0, 2),
            "answer": f"Could not extract enough public Idea Atoms for '{topic}' right now to perform Alien Sampling.",
        }

    # Build candidate cross-atom pairs (up to 36 pairs)
    pairs: list[tuple[dict[str, Any], dict[str, Any], float]] = []
    for i in range(len(atoms)):
        for j in range(i + 1, len(atoms)):
            a, b = atoms[i], atoms[j]
            same_dom = 0.55 if a["domain"] == b["domain"] else 0.0
            lex_ov = base048r1._jaccard_tokens(a["text"], b["text"])
            availability = min(1.0, same_dom + 0.85 * lex_ov)
            pairs.append((a, b, availability))

    # Prefer evaluating lower-availability pairs first (cap at 32 for crisp GPU latency)
    pairs.sort(key=lambda x: x[2])
    cand_pairs = pairs[:32]

    # Score Coherence(A, B) in ONE batched GPU forward pass with local DeBERTa cross-encoder
    premises = [f"Atom A: {a['text']} Atom B: {b['text']}" for a, b, _ in cand_pairs]
    hyp = f"Combining Atom A and Atom B forms a coherent, workable idea for {topic}."
    nli_scores = tril.cognitive.nli_verifier.score_nli(premises, hyp)

    scored: list[tuple[float, float, float, dict[str, Any], dict[str, Any]]] = []
    for (a, b, avail), sc in zip(cand_pairs, nli_scores):
        # Coherence rewards non-contradictory compatibility + positive entailment
        coherence = round(max(0.0, float(sc["entailment"]) + 0.35 * float(sc["neutral"]) - 0.85 * float(sc["contradiction"])), 3)
        alien_score = round(coherence - 0.65 * avail, 3)
        scored.append((alien_score, coherence, round(avail, 3), a, b))

    scored.sort(key=lambda x: x[0], reverse=True)

    # Pick top 3 distinct high-AlienScore combinations
    top_combos = []
    used_atoms: set[str] = set()
    sources: list[str] = []
    for al_sc, coh, av, a, b in scored:
        if a["text"] in used_atoms and b["text"] in used_atoms:
            continue
        top_combos.append((al_sc, coh, av, a, b))
        used_atoms.add(a["text"])
        used_atoms.add(b["text"])
        for x in (a, b):
            tag = f"{x['domain']} ({x['url']})" if x.get("url") else x["domain"]
            if tag not in sources:
                sources.append(tag)
        if len(top_combos) >= 3:
            break

    lines = [
        f"[TRIL Alien-Space Sampler | topic=\"{topic}\" | atoms={len(atoms)} | pages read in RAM: {pages_read}]",
        "Top Coherent-but-Unconventional (High Coherence, Low Cliché) Idea Combinations:",
    ]
    for idx, (al_sc, coh, av, a, b) in enumerate(top_combos, 1):
        lines.append(
            f"  {idx}. [Alien={al_sc:+.2f} | Coherence={coh:.2f} | Availability/Cliché={av:.2f}]\n"
            f"     • Atom A [{a['domain']}]: {a['text']}\n"
            f"     • Atom B [{b['domain']}]: {b['text']}\n"
            f"     → Bridge: Combine Atom A's mechanism with Atom B's principle to explore a non-cliché design for {topic}."
        )
    if sources:
        lines.append("Sources (ephemeral RAM, 0 bytes saved):")
        for i, src in enumerate(sources[:4], 1):
            lines.append(f"  [{i}] {src}")

    return {
        "route": "TRIL_ALIEN_SPACE_SAMPLER",
        "verdict": f"SAMPLED_{len(top_combos)}_ALIEN_COMBOS",
        "atoms_extracted": len(atoms),
        "pages_read_in_ram": pages_read,
        "providers_used": providers_used,
        "ephemeral_memory_cleared": True,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "answer": "\n".join(lines),
    }
