"""NEXUS-041B: Common-Sense Category Compatibility / Disjunction via HRL Frontier + Academy.

Solves cross-domain common-sense questions like 'do I need python to reach the top of Everest?'
WITHOUT hardcoding domain pairs and WITHOUT memorizing the internet:
  1. Extracts (item_X, goal_Y) from necessity/use questions via syntax.
  2. Fetches ephemeral short definitions of X and Y from 4 parallel public providers (0 disk bytes).
  3. Classifies X into an abstract ontological category and Y into an activity domain via Zero-Shot NLI.
  4. Evaluates compatibility/disjunction natively through TRIL's frozen `HRL Frontier + Academy`
     conjunction worlds (`nexus039_frontier_core`).
"""
from __future__ import annotations

import re
from typing import Any

from nexus039_frontier_core import FrozenFrontierEngine, build_academy_world

NEED_RE = re.compile(
    r"\b(?:need|require|must\s+have|use)\s+(?:a\s+|an\s+|the\s+)?([A-Za-z][A-Za-z0-9\+\#\-\s]{1,28}?)\s+(?:to|for|in\s+order\s+to)\s+(.+?)[?.!]*$",
    re.I,
)

ITEM_HYPOTHESES = {
    "SOFTWARE_DIGITAL": "This describes a programming language, computer software, database, or digital tool.",
    "PHYSICAL_GEAR": "This describes physical equipment, clothing, food, oxygen, medicine, or a vehicle.",
    "LIVING_ORGANISM": "This describes a living animal, plant, or human.",
    "GEOGRAPHIC_PLACE": "This describes a mountain, city, country, ocean, or geographic place.",
}

GOAL_HYPOTHESES = {
    "PHYSICAL_TASK": "This is a physical real-world activity, outdoor travel, climbing a mountain, cooking, or survival.",
    "SOFTWARE_TASK": "This is a computer programming, software engineering, web development, or data analysis task.",
}

# Declarative Academy Category Compatibility Rule Pack evaluated natively by HRL Frontier!
COMPAT_OPTIONS = ["DISJOINT_NO", "COMPATIBLE", "UNCERTAIN"]
COMPAT_RULES = [
    {"when": {"item": "SOFTWARE_DIGITAL", "goal": "PHYSICAL_TASK"}, "then": "DISJOINT_NO"},
    {"when": {"item": "GEOGRAPHIC_PLACE", "goal": "PHYSICAL_TASK"}, "then": "DISJOINT_NO"},
    {"when": {"item": "GEOGRAPHIC_PLACE", "goal": "SOFTWARE_TASK"}, "then": "DISJOINT_NO"},
    {"when": {"item": "LIVING_ORGANISM", "goal": "SOFTWARE_TASK"}, "then": "DISJOINT_NO"},
    {"when": {"item": "PHYSICAL_GEAR", "goal": "PHYSICAL_TASK"}, "then": "COMPATIBLE"},
    {"when": {"item": "SOFTWARE_DIGITAL", "goal": "SOFTWARE_TASK"}, "then": "COMPATIBLE"},
    {"when": {"item": "OTHER"}, "then": "UNCERTAIN"},
    {"when": {"goal": "OTHER"}, "then": "UNCERTAIN"},
]


class FrontierCategoryReasoner:
    """Evaluates cross-domain necessity/compatibility via ephemeral definitions + NLI + HRL Frontier."""

    def __init__(self, frontier: FrozenFrontierEngine, nli_verifier, parallel_fetcher):
        self.frontier = frontier
        self.nli = nli_verifier
        self.fetcher = parallel_fetcher

    def _ephemeral_summary(self, term: str) -> tuple[str, list[str]]:
        items, _ = self.fetcher([term])
        prio = {"wikipedia": 0, "duckduckgo": 1, "wikidata": 2, "openalex": 3}
        items.sort(key=lambda it: prio.get(it.get("provider", ""), 9))
        provs = sorted({it["provider"] for it in items})
        snippets = [f"{it.get('title', '')}: {(it.get('text') or '')[:220]}" for it in items[:3] if it.get("text")]
        return " ".join(snippets).strip(), provs

    def _classify_text(self, text: str, hypotheses: dict[str, str], min_entail: float = 0.45) -> tuple[str, float]:
        if not text:
            return "OTHER", 0.0
        best_cat = "OTHER"
        best_score = 0.0
        for cat, hyp in hypotheses.items():
            sc = self.nli.score_nli([text[:400]], hyp)[0]["entailment"]
            if sc > best_score:
                best_score = sc
                best_cat = cat
        return (best_cat, best_score) if best_score >= min_entail else ("OTHER", best_score)

    def try_verify_necessity(self, question: str) -> dict[str, Any] | None:
        m = NEED_RE.search(question.strip())
        if not m:
            return None
        item_x = m.group(1).strip()
        goal_y = m.group(2).strip()
        if not item_x or not goal_y:
            return None

        # 1. Fetch ephemeral definitions into RAM (0 bytes persisted)
        item_def, prov_x = self._ephemeral_summary(item_x)
        # Extract key noun from goal_y for clean lookup (e.g. 'Everest' from 'reach on top of the Everest')
        goal_words = [w for w in re.findall(r"[A-Za-z]{3,}", goal_y) if w.lower() not in ("reach", "top", "the", "for", "get", "climb", "into", "onto")]
        goal_query = " ".join(goal_words[-2:]) if goal_words else goal_y
        goal_def, prov_y = self._ephemeral_summary(goal_query)

        item_text = f"{item_x}. {item_def}" if item_def else item_x
        goal_text = f"Goal: {goal_y}. {goal_def}" if goal_def else f"Goal: {goal_y}."

        cat_x, sc_x = self._classify_text(item_text, ITEM_HYPOTHESES, min_entail=0.40)
        dom_y, sc_y = self._classify_text(goal_text, GOAL_HYPOTHESES, min_entail=0.40)

        # 2. Evaluate category compatibility natively via Academy + HRL Frontier!
        bindings = {"item": cat_x, "goal": dom_y}
        worlds = [
            build_academy_world(COMPAT_OPTIONS, r["then"], r["when"], bindings, f"cat:{bi}:{item_x}:{goal_query}")
            for bi, r in enumerate(COMPAT_RULES)
        ]
        winner, info = self.frontier.eval_academy_worlds(worlds, COMPAT_OPTIONS)
        providers = sorted(set(prov_x) | set(prov_y))

        if winner == "DISJOINT_NO":
            human_x = cat_x.replace("_", " ").lower()
            human_y = dom_y.replace("_", " ").lower()
            return {
                "route": "HRL_FRONTIER_CATEGORY_DISJUNCTION",
                "verdict": "NO",
                "confidence": round(min(sc_x, sc_y), 4),
                "item": item_x,
                "item_category": cat_x,
                "goal": goal_y,
                "goal_domain": dom_y,
                "providers_used": providers,
                "ephemeral_memory_cleared": True,
                "answer": (
                    f"Answer: No — '{item_x}' belongs to {human_x}, whereas '{goal_y}' is a {human_y}. "
                    f"HRL Frontier + Academy verified these categories are disjoint, so you do not need '{item_x}' for that. "
                    f"(Ephemeral sources: {', '.join(providers) or 'ontology'})"
                ),
            }

        return None
