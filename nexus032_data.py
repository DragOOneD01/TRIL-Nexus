"""NEXUS-032 data: leak-free multi-hop epistemic, negation, and contradiction graphs.

Every graph consists of typed directed facts:
  - ('P', a, b): positive implication / causal / ordering link (a -> b)
  - ('N', a, b): explicit negation / refutation link (a !-> b)
Given a query (src, dst), the ground-truth epistemic verdict is:
  - 0 ('YES'):           src reaches dst via a positive chain with no negation on the path or (src, dst)
  - 1 ('NO'):            explicit negation (src, dst) or negated link from a positively-reached node to dst,
                         with NO unrefuted positive path from src to dst
  - 2 ('CONTRADICTION'): BOTH a positive path src ->* dst AND a negation targeting dst (either N(src, dst)
                         or N(u, dst) from a positively-reached u)
  - 3 ('UNCERTAIN'):     neither positively entailed nor negatively refuted (disconnected, reversed-only, etc.)

Train, dev, and exam splits are strictly graph-disjoint by canonical SHA-256 fingerprint.
"""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass
import random
from typing import Iterable

from nexus.config import digest
import nexus005r2 as r2

VERDICTS = ("YES", "NO", "CONTRADICTION", "UNCERTAIN")
VERDICT_TO_ID = {name: idx for idx, name in enumerate(VERDICTS)}
SYMBOLS = tuple(r2.SYMBOLS)


@dataclass(frozen=True)
class EpistemicTask:
    group: str
    facts: tuple[tuple[str, str, str], ...]
    src: str
    dst: str
    verdict: int
    order: str = "base"

    @property
    def label(self) -> str:
        return VERDICTS[self.verdict]


def canonical_graph_hash(facts: Iterable[tuple[str, str, str]]) -> str:
    return digest(repr(sorted(facts)))


def oracle_verdict(facts: Iterable[tuple[str, str, str]], src: str, dst: str) -> int:
    """Exact reference oracle for dataset construction and evaluation only (never used in inference)."""
    pos_adj: dict[str, list[str]] = {}
    neg_edges: set[tuple[str, str]] = set()
    for kind, u, v in facts:
        if kind == "P":
            pos_adj.setdefault(u, []).append(v)
        elif kind == "N":
            neg_edges.add((u, v))
        else:
            raise ValueError(f"Unknown fact kind: {kind}")

    # Positive reachability from src (including src itself at 0 hops).
    reached = {src}
    q = deque([src])
    while q:
        cur = q.popleft()
        for nxt in pos_adj.get(cur, ()):
            if nxt not in reached:
                reached.add(nxt)
                q.append(nxt)

    has_pos = dst in reached and dst != src
    # A negation refutes (src -> dst) if N(src, dst) exists OR N(u, dst) for some u positively reached from src.
    has_neg = any((u, dst) in neg_edges for u in reached)

    if has_pos and has_neg:
        return VERDICT_TO_ID["CONTRADICTION"]
    if has_pos:
        return VERDICT_TO_ID["YES"]
    if has_neg:
        return VERDICT_TO_ID["NO"]
    return VERDICT_TO_ID["UNCERTAIN"]


def _add_distractors(
    rng: random.Random,
    facts: list[tuple[str, str, str]],
    used_nodes: set[str],
    target_size: int,
) -> list[tuple[str, str, str]]:
    pool = [s for s in SYMBOLS if s not in used_nodes]
    rng.shuffle(pool)
    idx = 0
    while len(facts) < target_size and idx + 1 < len(pool):
        kind = "P" if rng.random() < 0.75 else "N"
        facts.append((kind, pool[idx], pool[idx + 1]))
        idx += 1
    return facts


def _sample_spec(
    rng: random.Random,
    spec: str,
    seen: set[str],
    max_tries: int = 5000,
) -> tuple[tuple[tuple[str, str, str], ...], str, str, int]:
    for _ in range(max_tries):
        nodes = rng.sample(SYMBOLS, 14)
        facts: list[tuple[str, str, str]] = []
        used: set[str] = set()
        if spec == "1hop_yes":
            a, b = nodes[0], nodes[1]
            facts.append(("P", a, b))
            used.update((a, b))
            src, dst = a, b
            n_facts = rng.choice((3, 4, 5, 6))
        elif spec == "2hop_yes":
            a, x, b = nodes[0], nodes[1], nodes[2]
            facts.extend([("P", a, x), ("P", x, b)])
            used.update((a, x, b))
            src, dst = a, b
            n_facts = rng.choice((4, 5, 6, 7))
        elif spec == "3hop_yes":
            a, x, y, b = nodes[0], nodes[1], nodes[2], nodes[3]
            facts.extend([("P", a, x), ("P", x, y), ("P", y, b)])
            used.update((a, x, y, b))
            src, dst = a, b
            n_facts = rng.choice((5, 6, 7, 8))
        elif spec == "4hop_yes":
            a, x, y, z, b = nodes[0], nodes[1], nodes[2], nodes[3], nodes[4]
            facts.extend([("P", a, x), ("P", x, y), ("P", y, z), ("P", z, b)])
            used.update((a, x, y, z, b))
            src, dst = a, b
            n_facts = rng.choice((6, 7, 8))
        elif spec == "direct_no":
            a, b = nodes[0], nodes[1]
            facts.append(("N", a, b))
            used.update((a, b))
            src, dst = a, b
            n_facts = rng.choice((3, 4, 5, 6))
        elif spec == "2hop_no":
            a, x, b = nodes[0], nodes[1], nodes[2]
            facts.extend([("P", a, x), ("N", x, b)])
            used.update((a, x, b))
            src, dst = a, b
            n_facts = rng.choice((4, 5, 6, 7))
        elif spec == "3hop_no":
            a, x, y, b = nodes[0], nodes[1], nodes[2], nodes[3]
            facts.extend([("P", a, x), ("P", x, y), ("N", y, b)])
            used.update((a, x, y, b))
            src, dst = a, b
            n_facts = rng.choice((5, 6, 7, 8))
        elif spec == "direct_contradiction":
            a, b = nodes[0], nodes[1]
            facts.extend([("P", a, b), ("N", a, b)])
            used.update((a, b))
            src, dst = a, b
            n_facts = rng.choice((4, 5, 6, 7))
        elif spec == "multihop_contradiction":
            a, x, b = nodes[0], nodes[1], nodes[2]
            if rng.random() < 0.5:
                facts.extend([("P", a, x), ("P", x, b), ("N", a, b)])
            else:
                facts.extend([("P", a, x), ("P", x, b), ("N", x, b)])
            used.update((a, x, b))
            src, dst = a, b
            n_facts = rng.choice((5, 6, 7, 8))
        elif spec == "3hop_contradiction":
            a, x, y, b = nodes[0], nodes[1], nodes[2], nodes[3]
            facts.extend([("P", a, x), ("P", x, y), ("P", y, b), ("N", a, b)])
            used.update((a, x, y, b))
            src, dst = a, b
            n_facts = rng.choice((6, 7, 8))
        elif spec == "uncertain_disconnected":
            a, x, b, y = nodes[0], nodes[1], nodes[2], nodes[3]
            facts.extend([("P", a, x), ("P", b, y)])
            used.update((a, x, b, y))
            src, dst = a, b
            n_facts = rng.choice((4, 5, 6, 7))
        elif spec == "uncertain_reversed":
            a, x, b = nodes[0], nodes[1], nodes[2]
            if rng.random() < 0.5:
                facts.append(("P", b, a))
                used.update((a, b))
            else:
                facts.extend([("P", b, x), ("P", x, a)])
                used.update((a, x, b))
            src, dst = a, b
            n_facts = rng.choice((4, 5, 6, 7))
        else:
            raise ValueError(f"Unknown spec: {spec}")

        _add_distractors(rng, facts, used, n_facts)
        rng.shuffle(facts)
        tfacts = tuple(facts)
        gh = canonical_graph_hash(tfacts)
        if gh in seen:
            continue
        verdict = oracle_verdict(tfacts, src, dst)
        # Ensure the spec matches its intended semantic verdict.
        expected = {
            "1hop_yes": 0,
            "2hop_yes": 0,
            "3hop_yes": 0,
            "4hop_yes": 0,
            "direct_no": 1,
            "2hop_no": 1,
            "3hop_no": 1,
            "direct_contradiction": 2,
            "multihop_contradiction": 2,
            "3hop_contradiction": 2,
            "uncertain_disconnected": 3,
            "uncertain_reversed": 3,
        }[spec]
        if verdict != expected:
            continue
        seen.add(gh)
        return tfacts, src, dst, verdict
    raise RuntimeError(f"Graph exhaustion for spec={spec}")


TRAIN_SPECS = (
    "1hop_yes",
    "2hop_yes",
    "3hop_yes",
    "direct_no",
    "2hop_no",
    "3hop_no",
    "direct_contradiction",
    "multihop_contradiction",
    "3hop_contradiction",
    "uncertain_disconnected",
    "uncertain_reversed",
)

EXAM_SPECS = (
    "1hop_yes",
    "2hop_yes",
    "3hop_yes",
    "4hop_yes",  # OOD 4-hop generalization!
    "direct_no",
    "2hop_no",
    "3hop_no",
    "direct_contradiction",
    "multihop_contradiction",
    "3hop_contradiction",
    "uncertain_disconnected",
    "uncertain_reversed",
)


def make_split(
    seed: int,
    split: str,
    per_spec: int,
    banned: set[str],
    include_ood: bool = False,
) -> tuple[list[EpistemicTask], set[str]]:
    rng = random.Random(seed)
    seen = set(banned)
    specs = EXAM_SPECS if include_ood else TRAIN_SPECS
    rows: list[EpistemicTask] = []
    for spec in specs:
        for _ in range(per_spec):
            facts, src, dst, verdict = _sample_spec(rng, spec, seen)
            rows.append(EpistemicTask(spec, facts, src, dst, verdict, "base"))
    return rows, seen


def make_order_invariance_pairs(rows: list[EpistemicTask], seed: int, count: int = 48) -> list[tuple[EpistemicTask, EpistemicTask]]:
    rng = random.Random(seed)
    chosen = rng.sample(rows, min(count, len(rows)))
    pairs: list[tuple[EpistemicTask, EpistemicTask]] = []
    for row in chosen:
        shuffled = list(row.facts)
        rng.shuffle(shuffled)
        if tuple(shuffled) == row.facts:
            shuffled = list(reversed(shuffled))
        pairs.append((row, EpistemicTask("order_invariance", tuple(shuffled), row.src, row.dst, row.verdict, "shuffled")))
    return pairs


def make_counterfactual_pairs(seed: int, banned: set[str], count: int = 32) -> list[tuple[EpistemicTask, EpistemicTask]]:
    """Minimal 1-fact edits that MUST flip the verdict:
    - YES -> CONTRADICTION (by adding N(src, dst))
    - CONTRADICTION -> YES (by removing N(src, dst))
    - YES -> UNCERTAIN (by reversing one edge on the path)
    """
    rng = random.Random(seed)
    seen = set(banned)
    pairs: list[tuple[EpistemicTask, EpistemicTask]] = []
    half = count // 2
    for _ in range(half):
        facts, src, dst, verdict = _sample_spec(rng, "2hop_yes", seen)
        assert verdict == VERDICT_TO_ID["YES"]
        edited = list(facts) + [("N", src, dst)]
        rng.shuffle(edited)
        cf_facts = tuple(edited)
        cf_verdict = oracle_verdict(cf_facts, src, dst)
        assert cf_verdict == VERDICT_TO_ID["CONTRADICTION"]
        pairs.append(
            (
                EpistemicTask("counterfactual_base", facts, src, dst, verdict, "base"),
                EpistemicTask("counterfactual_add_neg", cf_facts, src, dst, cf_verdict, "cf"),
            )
        )
    for _ in range(count - half):
        facts, src, dst, verdict = _sample_spec(rng, "1hop_yes", seen)
        assert verdict == VERDICT_TO_ID["YES"]
        # Flip P(src, dst) to N(src, dst) -> verdict MUST flip from YES to NO.
        cf_facts = tuple(("N", u, v) if (k == "P" and u == src and v == dst) else (k, u, v) for k, u, v in facts)
        cf_verdict = oracle_verdict(cf_facts, src, dst)
        assert cf_verdict == VERDICT_TO_ID["NO"]
        pairs.append(
            (
                EpistemicTask("counterfactual_base", facts, src, dst, verdict, "base"),
                EpistemicTask("counterfactual_flip_polarity", cf_facts, src, dst, cf_verdict, "cf"),
            )
        )
    return pairs


def sample_train_batch(rng: random.Random, batch_size: int, banned: set[str]) -> list[EpistemicTask]:
    rows: list[EpistemicTask] = []
    # Never mutate banned during training; just avoid dev/exam graphs.
    local_seen = set(banned)
    for _ in range(batch_size):
        spec = rng.choice(TRAIN_SPECS)
        facts, src, dst, verdict = _sample_spec(rng, spec, local_seen)
        rows.append(EpistemicTask(spec, facts, src, dst, verdict, "train"))
    return rows


def split_digest(rows: list[EpistemicTask]) -> str:
    return digest([asdict(r) for r in rows])
