"""NEXUS-039 Module 1: Multi-Axis Comparison, Trade-Off & Interpolation via HRL Frontier + Academy.

Zero brute-force training, zero weight updates, zero hardcoded task answers:
Every interpolation (`between A and B`) and multi-axis comparison (`dominance vs trade-off`)
is encoded into Academy rule-branch conjunction worlds and solved natively by TRIL's frozen
HRL Frontier (`nexus009` / `006` / `007`).
"""
from __future__ import annotations

from typing import Any

from nexus038a_data import AxisTask, COMPARE_VERDICTS, INTERP_VERDICTS
from nexus039_frontier_core import FrozenFrontierEngine, build_academy_world

# Explicit declarative Academy rule packs (transparent schemas, NOT hardcoded test answers).
INTERP_OPTIONS = list(INTERP_VERDICTS)  # ["HIGH", "MEDIUM", "LOW", "UNCERTAIN"]
INTERP_RULES = [
    # Direct value overrides (when target entity already has a value on the queried axis)
    {"when": {"direct": "H"}, "then": "HIGH"},
    {"when": {"direct": "M"}, "then": "MEDIUM"},
    {"when": {"direct": "L"}, "then": "LOW"},
    # Between-interpolation rules (when direct == 'NONE' and entity is between e1 and e2)
    {"when": {"direct": "NONE", "v1": "H", "v2": "H"}, "then": "HIGH"},
    {"when": {"direct": "NONE", "v1": "L", "v2": "L"}, "then": "LOW"},
    {"when": {"direct": "NONE", "v1": "H", "v2": "L"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "L", "v2": "H"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "H", "v2": "M"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "M", "v2": "H"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "L", "v2": "M"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "M", "v2": "L"}, "then": "MEDIUM"},
    {"when": {"direct": "NONE", "v1": "M", "v2": "M"}, "then": "MEDIUM"},
    # Missing endpoint or missing relation -> UNCERTAIN
    {"when": {"direct": "NONE", "v1": "NONE"}, "then": "UNCERTAIN"},
    {"when": {"direct": "NONE", "v2": "NONE"}, "then": "UNCERTAIN"},
]

PAIRWISE_OPTIONS = ["A_WINS", "B_WINS", "TIE"]
PAIRWISE_RULES = [
    {"when": {"a": "H", "b": "L"}, "then": "A_WINS"},
    {"when": {"a": "H", "b": "M"}, "then": "A_WINS"},
    {"when": {"a": "M", "b": "L"}, "then": "A_WINS"},
    {"when": {"a": "L", "b": "H"}, "then": "B_WINS"},
    {"when": {"a": "M", "b": "H"}, "then": "B_WINS"},
    {"when": {"a": "L", "b": "M"}, "then": "B_WINS"},
    {"when": {"a": "H", "b": "H"}, "then": "TIE"},
    {"when": {"a": "M", "b": "M"}, "then": "TIE"},
    {"when": {"a": "L", "b": "L"}, "then": "TIE"},
]

AGG_OPTIONS = list(COMPARE_VERDICTS)  # ["A_DOMINATES", "B_DOMINATES", "TRADEOFF", "TIE_OR_UNCERTAIN"]
AGG_RULES = [
    {"when": {"a_win": "1", "b_win": "0"}, "then": "A_DOMINATES"},
    {"when": {"a_win": "0", "b_win": "1"}, "then": "B_DOMINATES"},
    {"when": {"a_win": "1", "b_win": "1"}, "then": "TRADEOFF"},
    {"when": {"a_win": "0", "b_win": "0"}, "then": "TIE_OR_UNCERTAIN"},
]


class FrontierAcademyAxisSolver:
    """Solves multi-axis interpolation & dominance/trade-off tasks via HRL Frontier + Academy."""

    def __init__(self, frontier: FrozenFrontierEngine):
        self.frontier = frontier

    def _run_rule_pack(
        self,
        rules: list[dict[str, Any]],
        options: list[str],
        bindings: dict[str, str],
        tag: str,
    ) -> tuple[str | None, dict[str, Any]]:
        worlds = [
            build_academy_world(options, r["then"], r["when"], bindings, f"{tag}:{bi}:{sorted(bindings.items())}")
            for bi, r in enumerate(rules)
        ]
        return self.frontier.eval_academy_worlds(worlds, options)

    def solve_interp(self, facts: tuple[tuple[str, str, str, str], ...], ent: str, axis: str) -> tuple[int, dict[str, Any]]:
        vals: dict[tuple[str, str], str] = {}
        betweens: dict[str, list[tuple[str, str]]] = {}
        for f in facts:
            if f[0] == "V":
                vals[(f[1], f[2])] = f[3]
            elif f[0] == "B":
                betweens.setdefault(f[1], []).append((f[2], f[3]))

        direct = vals.get((ent, axis), "NONE")
        v1 = "NONE"
        v2 = "NONE"
        if direct == "NONE" and ent in betweens:
            e1, e2 = betweens[ent][0]
            v1 = vals.get((e1, axis), "NONE")
            v2 = vals.get((e2, axis), "NONE")

        bindings = {"direct": direct, "v1": v1, "v2": v2}
        winner, info = self._run_rule_pack(INTERP_RULES, INTERP_OPTIONS, bindings, f"interp:{ent}:{axis}")
        verdict = INTERP_OPTIONS.index(winner) if winner in INTERP_OPTIONS else 3
        return verdict, {"bindings": bindings, "winner": winner, "frontier_info": info}

    def solve_compare(self, facts: tuple[tuple[str, str, str, str], ...], e1: str, e2: str) -> tuple[int, dict[str, Any]]:
        vals: dict[tuple[str, str], str] = {}
        axes1: set[str] = set()
        axes2: set[str] = set()
        for f in facts:
            if f[0] == "V":
                vals[(f[1], f[2])] = f[3]
                if f[1] == e1:
                    axes1.add(f[2])
                elif f[1] == e2:
                    axes2.add(f[2])

        shared = sorted(axes1 & axes2)
        if not shared:
            return 3, {"shared_axes": [], "winner": "TIE_OR_UNCERTAIN"}

        axis_outcomes: dict[str, str] = {}
        a_win = False
        b_win = False
        for ax in shared:
            w, _ = self._run_rule_pack(
                PAIRWISE_RULES,
                PAIRWISE_OPTIONS,
                {"a": vals[(e1, ax)], "b": vals[(e2, ax)]},
                f"pair:{e1}:{e2}:{ax}",
            )
            axis_outcomes[ax] = w or "TIE"
            if w == "A_WINS":
                a_win = True
            elif w == "B_WINS":
                b_win = True

        agg_bindings = {"a_win": "1" if a_win else "0", "b_win": "1" if b_win else "0"}
        winner, info = self._run_rule_pack(AGG_RULES, AGG_OPTIONS, agg_bindings, f"agg:{e1}:{e2}")
        verdict = AGG_OPTIONS.index(winner) if winner in AGG_OPTIONS else 3
        return verdict, {"shared_axes": shared, "axis_outcomes": axis_outcomes, "winner": winner, "frontier_info": info}

    def solve_task(self, task: AxisTask) -> tuple[int, dict[str, Any]]:
        if task.query_kind == "I":
            return self.solve_interp(task.facts, task.q1, task.q2)
        return self.solve_compare(task.facts, task.q1, task.q2)
