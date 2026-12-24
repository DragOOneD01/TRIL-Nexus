"""NEXUS-040 Module A: Natural English -> Multi-Axis Frontier/Academy Parser.

Extracts multi-axis scalar attributes (`HIGH`/`LOW`/`MEDIUM`) and `between` relations from
free-form English comparative descriptions (e.g. 'one AI is fast but gives bad answers, the
second is slow but gives good answers. The third is between them.') and solves them natively
through TRIL's frozen `HRL Frontier + Academy` engine (`nexus039_academy_axis`).
"""
from __future__ import annotations

import re
from typing import Any

from nexus038a_data import COMPARE_VERDICTS, INTERP_VERDICTS
from nexus039_academy_axis import FrontierAcademyAxisSolver

# Polarity lexicons for general scalar axes (linguistic polarity pairs, domain-agnostic).
HIGH_MARKERS = {
    "fast": "speed", "quick": "speed", "rapid": "speed", "high speed": "speed",
    "good": "quality", "accurate": "quality", "reliable": "quality", "smart": "quality", "strong": "strength",
    "heavily defended": "defense", "heavy defense": "defense", "well defended": "defense", "armored": "defense",
    "a lot of firepower": "firepower", "alot of firepower": "firepower", "high firepower": "firepower", "heavy firepower": "firepower",
    "expensive": "cost", "high": "level", "large": "size", "big": "size", "powerful": "power",
}
LOW_MARKERS = {
    "slow": "speed", "sluggish": "speed", "low speed": "speed",
    "bad": "quality", "poor": "quality", "inaccurate": "quality", "wrong": "quality", "weak": "strength",
    "weakly defended": "defense", "weak defended": "defense", "poorly defended": "defense", "lightly defended": "defense",
    "a bit of firepower": "firepower", "bit of firepower": "firepower", "low firepower": "firepower", "little firepower": "firepower",
    "cheap": "cost", "low": "level", "small": "size", "tiny": "size",
}

BETWEEN_RE = re.compile(r"\b(?:third|3rd|middle|other)\b.*\bbetween\b|\bbetween\s+them\b", re.I)
COMPARE_ENT_SPLIT_RE = re.compile(
    r"(?=\b(?:the\s+second|second\s+one|the\s+other|other\s+one|plane\s*2|ai\s*2)\b)",
    re.I,
)


def _extract_clause_axes(clause: str) -> dict[str, str]:
    low = clause.lower()
    found: dict[str, str] = {}
    # Match longer multi-word phrases first so 'weak defended' beats bare 'weak'
    for phrase, axis in sorted(HIGH_MARKERS.items(), key=lambda kv: len(kv[0]), reverse=True):
        if re.search(rf"\b{re.escape(phrase)}\b", low) and axis not in found:
            found[axis] = "H"
    for phrase, axis in sorted(LOW_MARKERS.items(), key=lambda kv: len(kv[0]), reverse=True):
        if re.search(rf"\b{re.escape(phrase)}\b", low) and axis not in found:
            found[axis] = "L"
    return found


def try_solve_natural_axis(
    premises: list[str],
    question: str,
    axis_solver: FrontierAcademyAxisSolver,
) -> dict[str, Any] | None:
    """Detect comparative/interpolative English premises and solve natively via HRL Frontier + Academy."""
    if not premises:
        return None
    full_ctx = " ".join(premises)
    parts = [p.strip() for p in COMPARE_ENT_SPLIT_RE.split(full_ctx) if p.strip()]
    if len(parts) < 2:
        return None

    ax_a = _extract_clause_axes(parts[0])
    # Second entity clause ends before any 'third/between' sentence
    rest_text = " ".join(parts[1:])
    between_match = BETWEEN_RE.search(rest_text)
    part_b = rest_text[: between_match.start()] if between_match else rest_text
    ax_b = _extract_clause_axes(part_b)

    shared_axes = sorted(set(ax_a) & set(ax_b))
    if not shared_axes:
        return None

    # Map named axes to single-digit HLR axis IDs ('1', '2', ...)
    axis_to_id = {name: str(i + 1) for i, name in enumerate(shared_axes[:6])}
    facts: list[tuple[str, str, str, str]] = []
    for name, aid in axis_to_id.items():
        facts.append(("V", "A", aid, ax_a[name]))
        facts.append(("V", "B", aid, ax_b[name]))

    # Case 1: Interpolation ("The third is between them. what does the third?")
    if between_match or re.search(r"\b(?:third|3rd|between)\b", question, re.I):
        facts.append(("B", "C", "A", "B"))
        tfacts = tuple(facts)
        results: dict[str, str] = {}
        for name, aid in axis_to_id.items():
            vid, _ = axis_solver.solve_interp(tfacts, "C", aid)
            results[name] = INTERP_VERDICTS[vid]
        desc = ", ".join(f"{val.lower()} {ax}" for ax, val in results.items())
        return {
            "route": "HRL_FRONTIER_ACADEMY_INTERPOLATION",
            "verdict": desc,
            "axes": results,
            "confidence": 1.0,
            "providers_used": [],
            "answer": f"Answer: Based on HRL Frontier + Academy interpolation, the third one sits in the middle with {desc}.",
        }

    # Case 2: Multi-axis dominance vs trade-off ("which plane will win?")
    tfacts = tuple(facts)
    vid, info = axis_solver.solve_compare(tfacts, "A", "B")
    verdict = COMPARE_VERDICTS[vid]
    a_leads = [name for name, aid in axis_to_id.items() if info["axis_outcomes"].get(aid) == "A_WINS"]
    b_leads = [name for name, aid in axis_to_id.items() if info["axis_outcomes"].get(aid) == "B_WINS"]

    if verdict == "TRADEOFF":
        msg = (
            f"Answer: Uncertain (Trade-Off) — the first leads on {', '.join(a_leads)}, "
            f"while the second leads on {', '.join(b_leads)}. Without extra rules or parameters, neither is guaranteed to win."
        )
    elif verdict == "A_DOMINATES":
        msg = f"Answer: The first option dominates across the compared attributes ({', '.join(a_leads)})."
    elif verdict == "B_DOMINATES":
        msg = f"Answer: The second option dominates across the compared attributes ({', '.join(b_leads)})."
    else:
        msg = "Answer: Tie / Uncertain — both options are equal on the compared attributes."

    return {
        "route": "HRL_FRONTIER_ACADEMY_COMPARE",
        "verdict": verdict,
        "axes": info["axis_outcomes"],
        "confidence": 1.0,
        "providers_used": [],
        "answer": msg,
    }
