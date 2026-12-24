"""NEXUS-038A data: leak-free multi-axis comparison, trade-off, and interpolation graphs.

Every task uses exact 7-token byte slots matching HLR's native slot architecture:
  - Attribute fact: ('V', entity, axis, level) -> 'V:<ent><axis><lvl>' where lvl in {'H','M','L'}
  - Between fact:   ('B', target, e1, e2)      -> 'B:<tgt><e1><e2>'    (target is between e1 and e2)
  - Queries:
      * kind == 'I' (Interpolation): 'I:<ent><axis>?' -> verdict in {0:HIGH, 1:MEDIUM, 2:LOW, 3:UNCERTAIN}
      * kind == 'C' (Comparison):    'C:<e1>?<e2>'    -> verdict in {0:A_DOMINATES, 1:B_DOMINATES, 2:TRADEOFF, 3:TIE_OR_UNCERTAIN}

Strictly graph-disjoint across train / dev / exam / diag splits.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import random
from typing import Iterable

from nexus.config import digest
import nexus005r2 as r2

ENTITIES = tuple(r2.SYMBOLS)  # Single-byte entity symbols
AXES = ("1", "2", "3", "4", "5", "6")
LEVELS = ("L", "M", "H")
LEVEL_TO_NUM = {"L": 0, "M": 1, "H": 2}

INTERP_VERDICTS = ("HIGH", "MEDIUM", "LOW", "UNCERTAIN")
COMPARE_VERDICTS = ("A_DOMINATES", "B_DOMINATES", "TRADEOFF", "TIE_OR_UNCERTAIN")


@dataclass(frozen=True)
class AxisTask:
    group: str
    query_kind: str  # 'I' or 'C'
    facts: tuple[tuple[str, str, str, str], ...]  # ('V', ent, axis, lvl) or ('B', tgt, e1, e2)
    q1: str  # entity (for 'I') or e1 (for 'C')
    q2: str  # axis (for 'I') or e2 (for 'C')
    verdict: int
    order: str = "base"


def canonical_axis_hash(facts: Iterable[tuple[str, str, str, str]], qkind: str, q1: str, q2: str) -> str:
    return digest(repr((sorted(facts), qkind, q1, q2)))


def oracle_interp(facts: Iterable[tuple[str, str, str, str]], ent: str, axis: str) -> int:
    """Exact reference oracle for interpolation queries (dataset construction & evaluation only)."""
    vals: dict[tuple[str, str], int] = {}
    betweens: dict[str, list[tuple[str, str]]] = {}
    for f in facts:
        if f[0] == "V":
            vals[(f[1], f[2])] = LEVEL_TO_NUM[f[3]]
        elif f[0] == "B":
            betweens.setdefault(f[1], []).append((f[2], f[3]))

    if (ent, axis) in vals:
        v = vals[(ent, axis)]
        return {2: 0, 1: 1, 0: 2}[v]  # HIGH=0, MEDIUM=1, LOW=2

    for e1, e2 in betweens.get(ent, ()):
        if (e1, axis) in vals and (e2, axis) in vals:
            v1, v2 = vals[(e1, axis)], vals[(e2, axis)]
            if v1 == 2 and v2 == 2:
                return 0  # HIGH
            if v1 == 0 and v2 == 0:
                return 2  # LOW
            return 1  # MEDIUM (between H and L, or involving M)
    return 3  # UNCERTAIN


def oracle_compare(facts: Iterable[tuple[str, str, str, str]], e1: str, e2: str) -> int:
    """Exact reference oracle for multi-axis dominance vs trade-off comparison."""
    vals: dict[tuple[str, str], int] = {}
    axes_e1: set[str] = set()
    axes_e2: set[str] = set()
    for f in facts:
        if f[0] == "V":
            vals[(f[1], f[2])] = LEVEL_TO_NUM[f[3]]
            if f[1] == e1:
                axes_e1.add(f[2])
            elif f[1] == e2:
                axes_e2.add(f[2])

    shared = axes_e1 & axes_e2
    if not shared:
        return 3  # TIE_OR_UNCERTAIN

    a_better = False
    b_better = False
    for ax in shared:
        v1, v2 = vals[(e1, ax)], vals[(e2, ax)]
        if v1 > v2:
            a_better = True
        elif v2 > v1:
            b_better = True

    if a_better and b_better:
        return 2  # TRADEOFF
    if a_better:
        return 0  # A_DOMINATES
    if b_better:
        return 1  # B_DOMINATES
    return 3  # TIE_OR_UNCERTAIN


TRAIN_SPECS = (
    "interp_between_med",     # e1=H, e2=L, B(c,e1,e2) -> MEDIUM (the 3rd AI problem!)
    "interp_between_high",    # e1=H, e2=H, B(c,e1,e2) -> HIGH
    "interp_between_low",     # e1=L, e2=L, B(c,e1,e2) -> LOW
    "interp_direct",          # direct V(c,ax,lvl) with distractors
    "interp_uncertain",       # missing one endpoint or unrelated -> UNCERTAIN
    "compare_a_dom",          # A >= B on 2-3 axes, strictly > on >=1
    "compare_b_dom",          # B >= A on 2-3 axes, strictly > on >=1
    "compare_tradeoff_2ax",   # A > B on ax1, B > A on ax2 -> TRADEOFF
    "compare_tradeoff_3ax",   # 3-axis trade-off (the 2-planes problem!) -> TRADEOFF
    "compare_tie_uncertain",  # equal on shared axes or disjoint axes -> TIE_OR_UNCERTAIN
)

EXAM_SPECS = TRAIN_SPECS + (
    "compare_tradeoff_4ax_ood",  # OOD 4-axis trade-off never seen in training!
)


def _sample_axis_spec(rng: random.Random, spec: str, seen: set[str], max_tries: int = 5000) -> AxisTask:
    for _ in range(max_tries):
        ents = rng.sample(ENTITIES, 6)
        a, b, c, d, e = ents[0], ents[1], ents[2], ents[3], ents[4]
        axs = rng.sample(AXES, 4)
        facts: list[tuple[str, str, str, str]] = []

        if spec == "interp_between_med":
            ax1, ax2 = axs[0], axs[1]
            # Classic 2-axis opposite trade-off (fast/bad vs slow/good) + third between them
            if rng.random() < 0.5:
                facts.extend([("V", a, ax1, "H"), ("V", b, ax1, "L"), ("V", a, ax2, "L"), ("V", b, ax2, "H")])
            else:
                facts.extend([("V", a, ax1, "L"), ("V", b, ax1, "H"), ("V", a, ax2, "H"), ("V", b, ax2, "L")])
            facts.append(("B", c, a, b))
            facts.append(("V", d, ax1, rng.choice(LEVELS)))  # distractor
            qkind, q1, q2 = "I", c, rng.choice((ax1, ax2))
            expected = 1  # MEDIUM

        elif spec == "interp_between_high":
            ax1, ax2 = axs[0], axs[1]
            facts.extend([("V", a, ax1, "H"), ("V", b, ax1, "H"), ("V", a, ax2, "L"), ("V", b, ax2, "H"), ("B", c, a, b)])
            facts.append(("V", d, ax1, "L"))
            qkind, q1, q2 = "I", c, ax1
            expected = 0  # HIGH

        elif spec == "interp_between_low":
            ax1, ax2 = axs[0], axs[1]
            facts.extend([("V", a, ax1, "L"), ("V", b, ax1, "L"), ("V", a, ax2, "H"), ("V", b, ax2, "L"), ("B", c, a, b)])
            facts.append(("V", d, ax1, "H"))
            qkind, q1, q2 = "I", c, ax1
            expected = 2  # LOW

        elif spec == "interp_direct":
            ax1, ax2 = axs[0], axs[1]
            lvl = rng.choice(LEVELS)
            facts.extend([("V", c, ax1, lvl), ("V", a, ax1, rng.choice(LEVELS)), ("V", b, ax2, rng.choice(LEVELS)), ("V", d, ax1, rng.choice(LEVELS))])
            qkind, q1, q2 = "I", c, ax1
            expected = {"H": 0, "M": 1, "L": 2}[lvl]

        elif spec == "interp_uncertain":
            ax1, ax2 = axs[0], axs[1]
            if rng.random() < 0.5:
                # Only one endpoint has ax1
                facts.extend([("V", a, ax1, rng.choice(LEVELS)), ("V", b, ax2, rng.choice(LEVELS)), ("B", c, a, b), ("V", d, ax1, "H")])
            else:
                # No between link and no direct value on ax1 for c
                facts.extend([("V", a, ax1, "H"), ("V", b, ax1, "L"), ("V", c, ax2, "M"), ("V", d, ax1, "L")])
            qkind, q1, q2 = "I", c, ax1
            expected = 3  # UNCERTAIN

        elif spec == "compare_a_dom":
            n_ax = rng.choice((2, 3))
            chosen = axs[:n_ax]
            strict_idx = rng.randrange(n_ax)
            for idx, ax in enumerate(chosen):
                if idx == strict_idx:
                    v1, v2 = rng.choice((("H", "L"), ("H", "M"), ("M", "L")))
                else:
                    v1, v2 = rng.choice((("H", "H"), ("M", "M"), ("H", "M"), ("H", "L")))
                facts.extend([("V", a, ax, v1), ("V", b, ax, v2)])
            facts.append(("V", c, chosen[0], rng.choice(LEVELS)))
            qkind, q1, q2 = "C", a, b
            expected = 0  # A_DOMINATES

        elif spec == "compare_b_dom":
            n_ax = rng.choice((2, 3))
            chosen = axs[:n_ax]
            strict_idx = rng.randrange(n_ax)
            for idx, ax in enumerate(chosen):
                if idx == strict_idx:
                    v2, v1 = rng.choice((("H", "L"), ("H", "M"), ("M", "L")))
                else:
                    v2, v1 = rng.choice((("H", "H"), ("M", "M"), ("H", "M"), ("H", "L")))
                facts.extend([("V", a, ax, v1), ("V", b, ax, v2)])
            facts.append(("V", c, chosen[0], rng.choice(LEVELS)))
            qkind, q1, q2 = "C", a, b
            expected = 1  # B_DOMINATES

        elif spec == "compare_tradeoff_2ax":
            ax1, ax2 = axs[0], axs[1]
            v1a, v1b = rng.choice((("H", "L"), ("H", "M"), ("M", "L")))
            v2b, v2a = rng.choice((("H", "L"), ("H", "M"), ("M", "L")))
            facts.extend([("V", a, ax1, v1a), ("V", b, ax1, v1b), ("V", a, ax2, v2a), ("V", b, ax2, v2b)])
            facts.append(("V", c, ax1, rng.choice(LEVELS)))
            qkind, q1, q2 = "C", a, b
            expected = 2  # TRADEOFF

        elif spec == "compare_tradeoff_3ax":
            # 3 axes (like speed + firepower vs defense!)
            ax1, ax2, ax3 = axs[0], axs[1], axs[2]
            facts.extend([
                ("V", a, ax1, "H"), ("V", b, ax1, "L"),
                ("V", a, ax2, "H"), ("V", b, ax2, "L"),
                ("V", a, ax3, "L"), ("V", b, ax3, "H"),
            ])
            qkind, q1, q2 = "C", a, b
            expected = 2  # TRADEOFF

        elif spec == "compare_tradeoff_4ax_ood":
            ax1, ax2, ax3, ax4 = axs[0], axs[1], axs[2], axs[3]
            facts.extend([
                ("V", a, ax1, "H"), ("V", b, ax1, "L"),
                ("V", a, ax2, "M"), ("V", b, ax2, "M"),
                ("V", a, ax3, "L"), ("V", b, ax3, "H"),
                ("V", a, ax4, "H"), ("V", b, ax4, "M"),
            ])
            qkind, q1, q2 = "C", a, b
            expected = 2  # TRADEOFF

        elif spec == "compare_tie_uncertain":
            ax1, ax2 = axs[0], axs[1]
            if rng.random() < 0.5:
                l1, l2 = rng.choice(LEVELS), rng.choice(LEVELS)
                facts.extend([("V", a, ax1, l1), ("V", b, ax1, l1), ("V", a, ax2, l2), ("V", b, ax2, l2)])
            else:
                facts.extend([("V", a, ax1, "H"), ("V", b, ax2, "H"), ("V", c, ax1, "L"), ("V", d, ax2, "L")])
            qkind, q1, q2 = "C", a, b
            expected = 3  # TIE_OR_UNCERTAIN
        else:
            raise ValueError(f"Unknown spec: {spec}")

        rng.shuffle(facts)
        tfacts = tuple(facts)
        gh = canonical_axis_hash(tfacts, qkind, q1, q2)
        if gh in seen:
            continue
        actual = oracle_interp(tfacts, q1, q2) if qkind == "I" else oracle_compare(tfacts, q1, q2)
        if actual != expected:
            continue
        seen.add(gh)
        return AxisTask(spec, qkind, tfacts, q1, q2, actual, "base")

    raise RuntimeError(f"Axis graph exhaustion for spec={spec}")


def make_axis_split(seed: int, per_spec: int, banned: set[str], include_ood: bool = False) -> tuple[list[AxisTask], set[str]]:
    rng = random.Random(seed)
    seen = set(banned)
    specs = EXAM_SPECS if include_ood else TRAIN_SPECS
    rows: list[AxisTask] = []
    for spec in specs:
        for _ in range(per_spec):
            rows.append(_sample_axis_spec(rng, spec, seen))
    return rows, seen


def sample_axis_batch(rng: random.Random, batch_size: int, weights: dict[str, float], banned: set[str]) -> list[AxisTask]:
    spec_list = list(TRAIN_SPECS)
    w_list = [weights.get(s, 1.0 / len(spec_list)) for s in spec_list]
    chosen = rng.choices(spec_list, weights=w_list, k=batch_size)
    local_seen = set(banned)
    return [_sample_axis_spec(rng, s, local_seen) for s in chosen]


def axis_split_digest(rows: list[AxisTask]) -> str:
    return digest([asdict(r) for r in rows])
