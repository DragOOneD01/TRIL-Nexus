"""NEXUS-126R1 causal HRL utility audit helpers.

The deterministic direct-edge witness exists ONLY as an audit control,
never as a production fallback choice. HRL Frontier remains the object under
test; no training, no checkpoint changes, no structural-estimator changes.
"""

import hashlib
import random

from nexus039_frontier_core import SYMS


MAX_GOALS_PER_BATCH = 12


def direct_edge_witness(evidence_sets):
    """Audit-only deterministic count: number of direct candidate->evidence edges."""
    return [len(evidence) for evidence in evidence_sets]


def witness_choice(counts):
    if not counts:
        return None
    best = max(counts)
    if best <= 0:
        return None
    winners = [i for i, value in enumerate(counts) if value == best]
    return winners[0] if len(winners) == 1 else None


class GraphAuditor:
    def __init__(self, frontier_selector):
        self.selector = frontier_selector
        self.engine = frontier_selector.engine

    def evaluate_direct(self, evidence_sets, universe, case_id, arm_id,
                        permutation_seed=0, max_goals=MAX_GOALS_PER_BATCH):
        """Evaluate a direct candidate->evidence graph through frozen HRL Frontier."""
        n = len(evidence_sets)
        if not n or not universe:
            return dict(
                status='NO_STRUCTURAL_EVIDENCE',
                selected_index=None,
                reachable_counts=[0] * n,
                max_count=0,
                tie=False,
                calls_delta=0,
                batches=[],
                universe_size=len(universe),
            )
        batch_limit = min(max_goals, max(1, 15 - n))
        if 1 + n + batch_limit > 16:
            raise ValueError('HRL Frontier graph capacity exceeded')
        reachable = [0] * n
        batches = []
        calls_before = self.engine.calls
        for start in range(0, len(universe), batch_limit):
            goals = universe[start:start + batch_limit]
            b = len(goals)
            used = 1 + n + b
            if used > 16:
                raise ValueError('HRL Frontier graph capacity exceeded')
            size = next(v for v in (6, 8, 12, 16) if v >= used)
            seed_key = hashlib.sha256(
                f'NEXUS126R1:{arm_id}:{case_id}:{permutation_seed}:{start}:'.encode('utf-8')
                + repr(goals).encode('utf-8')
            ).hexdigest()
            rng = random.Random(int(seed_key[:12], 16))
            syms = list(SYMS)
            rng.shuffle(syms)
            root = syms[0]
            candidate_syms = syms[1:1 + n]
            goal_syms = syms[1 + n:1 + n + b]
            edges = set()
            for sym in syms[:size]:
                if sym != root:
                    edges.add((root, sym))
            for i in range(n):
                evidence = evidence_sets[i]
                for j, goal in enumerate(goals):
                    if goal in evidence:
                        edges.add((candidate_syms[i], goal_syms[j]))
            pairs = [(candidate_syms[i], goal_syms[j])
                     for i in range(n) for j in range(b)]
            calls_before_batch = self.engine.calls
            distances = self.engine.distances(
                tuple(sorted(edges)), pairs, size,
                case_id=f'NEXUS126R1:{case_id}:{arm_id}:{permutation_seed}:{start}')
            calls_delta_batch = self.engine.calls - calls_before_batch
            matrix = []
            cursor = 0
            for i in range(n):
                row = []
                for j in range(b):
                    distance = int(distances[cursor])
                    cursor += 1
                    row.append(distance)
                    if (distance != self.engine.unreach
                            and distance != self.engine.abstain
                            and distance > 0):
                        reachable[i] += 1
                matrix.append(row)
            batches.append(dict(
                size=size,
                root=root,
                candidate_symbols=candidate_syms,
                goal_symbols=goal_syms,
                goals=goals,
                distances=matrix,
                calls_delta=int(calls_delta_batch),
                edges=[list(edge) for edge in sorted(edges)],
            ))
        calls_delta = self.engine.calls - calls_before
        max_count = max(reachable) if reachable else 0
        if max_count <= 0:
            status = 'HRL_NO_REACHABLE_CANDIDATE'
            selected_index = None
            tie = False
        else:
            best = [i for i, count in enumerate(reachable) if count == max_count]
            if len(best) != 1:
                status = 'HRL_TIE'
                selected_index = None
                tie = True
            else:
                status = 'HRL_SELECTED'
                selected_index = best[0]
                tie = False
        return dict(
            status=status,
            selected_index=selected_index,
            reachable_counts=reachable,
            max_count=max_count,
            tie=tie,
            calls_delta=int(calls_delta),
            batches=batches,
            universe_size=len(universe),
        )

    def multihop_probe(self, permutation_seed=0):
        """Synthetic audit graph: direct path 1, two-hop 2, three-hop 3."""
        seed_key = hashlib.sha256(
            f'NEXUS126R1:multihop:{permutation_seed}'.encode('utf-8')).hexdigest()
        rng = random.Random(int(seed_key[:12], 16))
        syms = list(SYMS)
        rng.shuffle(syms)
        root = syms[0]
        c0, c1, c2 = syms[1], syms[2], syms[3]
        i1, i0, goal = syms[4], syms[5], syms[6]
        edges = set()
        for sym in syms[:8]:
            if sym != root:
                edges.add((root, sym))
        edges.update({
            (c0, goal),
            (c1, i0), (i0, goal),
            (c2, i1), (i1, i0), (i0, goal),
        })
        pairs = [(c0, goal), (c1, goal), (c2, goal)]
        calls_before = self.engine.calls
        distances = self.engine.distances(
            tuple(sorted(edges)), pairs, 8,
            case_id=f'NEXUS126R1:multihop:{permutation_seed}')
        return dict(
            distances=[int(d) for d in distances],
            pairs=[list(pair) for pair in pairs],
            edges=[list(edge) for edge in sorted(edges)],
            calls_delta=int(self.engine.calls - calls_before),
            direct_edge_witness=[1, 0, 0],
        )

    def contradictory_probe(self, permutation_seed=0):
        """Reachability cannot express contradiction between two evidence goals."""
        sets = [
            {('evidence', 'P')},
            {('evidence', 'not_P')},
        ]
        universe = [('evidence', 'P'), ('evidence', 'not_P')]
        result = self.evaluate_direct(
            sets, universe, 'synthetic_contradiction', 'audit',
            permutation_seed=permutation_seed)
        result['contradiction_represented'] = False
        result['deterministic_direct_counts'] = direct_edge_witness(sets)
        return result

    def duplicate_probe(self, evidence_sets, universe, case_id, arm_id,
                        duplicate_candidate, permutation_seed=0):
        """Duplicate every evidence item for one candidate in an audit graph."""
        tagged_sets = []
        for i, evidence in enumerate(evidence_sets):
            if i != duplicate_candidate:
                tagged_sets.append({(goal, 0) for goal in evidence})
            else:
                tagged_sets.append(
                    {(goal, copy) for goal in evidence for copy in (0, 1)})
        tagged_universe = sorted(
            set().union(*tagged_sets) if any(tagged_sets) else [],
            key=repr)
        return self.evaluate_direct(
            tagged_sets, tagged_universe, case_id, arm_id,
            permutation_seed=permutation_seed)

    def removal_probe(self, evidence_sets, universe, case_id, arm_id,
                      selected_index, permutation_seed=0):
        """Remove one decisive evidence item from the selected candidate."""
        altered = [set(evidence) for evidence in evidence_sets]
        target = sorted(altered[selected_index], key=repr)
        removed = target[0] if target else None
        if removed is not None:
            altered[selected_index].discard(removed)
        remaining_universe = sorted(
            set().union(*altered) if any(altered) else [], key=repr)
        result = self.evaluate_direct(
            altered, remaining_universe, case_id, arm_id,
            permutation_seed=permutation_seed)
        result['removed_goal'] = removed
        return result
