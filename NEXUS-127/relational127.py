"""NEXUS-127 relational compression evidence graph over frozen HRL Frontier.

Common goal universe: union of C evidence (size-reducing behaviors) for valid
candidates. Candidate -> C anchors are direct edges. Behavior -> behavior
edges are actual one-step public-probe composition relations using S, add with
a public leaf (base variable/constants/seed library procedure), or doubling.
HRL Frontier predicts reachability from every candidate to every common goal
via multi-hop paths; candidate with most HRL-reachable common goals is selected.
No Python ranking/path encoding; BFS and direct-edge witnesses are audit-only.
"""

import hashlib
import random
from collections import deque

import nexus015g as G
import structural126
from nexus039_frontier_core import SYMS


PROBE_INPUTS = structural126.PROBE_INPUTS
MAX_GOALS_PER_GRAPH = 12


def probe_behavior(expr, mem):
    selector = G.Selector()
    values = []
    for x in PROBE_INPUTS:
        value, _steps = structural126.evaluate_expression_steps(
            expr, x, mem, selector)
        if value is None:
            return None
        values.append(value)
    return tuple(values)


def public_leaf_behaviors(seed_library, seed_mem):
    leaves = [tuple(PROBE_INPUTS)]
    for constant in (0, 1, 2):
        leaves.append(tuple([constant] * len(PROBE_INPUTS)))
    for name in sorted(seed_library):
        behavior = probe_behavior(
            ('call', name, [('var', 'a')]), seed_mem)
        if behavior is not None:
            leaves.append(behavior)
    unique = []
    seen = set()
    for behavior in leaves:
        if behavior not in seen:
            seen.add(behavior)
            unique.append(behavior)
    return unique


class RelationalUtilitySelector:
    def __init__(self, frontier_selector):
        self.selector = frontier_selector
        self.engine = frontier_selector.engine

    def build_graph(self, candidate_evidence_sets, universe,
                    seed_library, seed_mem):
        leaves = public_leaf_behaviors(seed_library, seed_mem)
        relations = []
        universe_set = set(universe)
        for left in universe:
            candidates = []
            successor = tuple(value + 1 for value in left)
            if successor in universe_set and successor != left:
                candidates.append(successor)
            doubled = tuple(value * 2 for value in left)
            if doubled in universe_set and doubled != left:
                candidates.append(doubled)
            for leaf in leaves:
                added = tuple(a + b for a, b in zip(left, leaf))
                if added in universe_set and added != left:
                    candidates.append(added)
            for right in sorted(set(candidates), key=repr):
                relations.append((left, right))
        relations = sorted(set(relations), key=repr)
        return dict(
            leaf_behaviors=leaves,
            relation_edges=relations,
            relation_edge_count=len(relations),
        )

    def bfs_witness_counts(self, candidate_sets, universe, relations):
        """Audit-only graph reachability count; never a production fallback."""
        adjacency = {}
        for left, right in relations:
            adjacency.setdefault(left, set()).add(right)
        counts = []
        for evidence in candidate_sets:
            seen = set(evidence)
            queue = deque(evidence)
            while queue:
                node = queue.popleft()
                for nxt in adjacency.get(node, ()):
                    if nxt not in seen:
                        seen.add(nxt)
                        queue.append(nxt)
            counts.append(len(seen & set(universe)))
        return counts

    def evaluate(self, candidate_sets, universe, relations, case_id,
                 permutation_seed=0):
        n = len(candidate_sets)
        if n == 0 or not universe:
            return dict(
                status='NO_RELATIONAL_EVIDENCE',
                selected_index=None,
                reachable_counts=[0] * n,
                direct_witness_counts=[0] * n,
                bfs_witness_counts=[0] * n,
                tie=False,
                calls_delta=0,
                graph=None,
                universe_size=len(universe),
            )
        if 1 + n + len(universe) > 16:
            raise ValueError(
                f'HRL Frontier graph capacity exceeded: {n} candidates + '
                f'{len(universe)} goals')
        used = 1 + n + len(universe)
        size = next(v for v in (6, 8, 12, 16) if v >= used)
        seed_key = hashlib.sha256(
            f'NEXUS127:{case_id}:{permutation_seed}:'.encode('utf-8')
            + repr(universe).encode('utf-8')
        ).hexdigest()
        rng = random.Random(int(seed_key[:12], 16))
        syms = list(SYMS)
        rng.shuffle(syms)
        root = syms[0]
        candidate_syms = syms[1:1 + n]
        behavior_syms = {behavior: syms[1 + n + i]
                         for i, behavior in enumerate(universe)}
        edges = set()
        for sym in syms[:size]:
            if sym != root:
                edges.add((root, sym))
        for i, evidence in enumerate(candidate_sets):
            for behavior in evidence:
                if behavior in behavior_syms:
                    edges.add((candidate_syms[i], behavior_syms[behavior]))
        for left, right in relations:
            if left in behavior_syms and right in behavior_syms:
                edges.add((behavior_syms[left], behavior_syms[right]))
        pairs = [(candidate_syms[i], behavior_syms[behavior])
                 for i in range(n) for behavior in universe]
        calls_before = self.engine.calls
        distances = self.engine.distances(
            tuple(sorted(edges)), pairs, size,
            case_id=f'NEXUS127:{case_id}:{permutation_seed}')
        calls_delta = self.engine.calls - calls_before
        reachable = [0] * n
        matrix = []
        cursor = 0
        for i in range(n):
            row = []
            for _behavior in universe:
                distance = int(distances[cursor])
                cursor += 1
                row.append(distance)
                if (distance != self.engine.unreach
                        and distance != self.engine.abstain
                        and distance > 0):
                    reachable[i] += 1
            matrix.append(row)
        max_count = max(reachable)
        if max_count <= 0:
            status = 'HRL_NO_REACHABLE_GOAL'
            selected_index = None
            tie = False
        else:
            best = [i for i, count in enumerate(reachable)
                    if count == max_count]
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
            direct_witness_counts=[len(evidence) for evidence in candidate_sets],
            bfs_witness_counts=self.bfs_witness_counts(
                candidate_sets, universe, relations),
            calls_delta=int(calls_delta),
            universe_size=len(universe),
            relation_edge_count=len(relations),
            graph=dict(
                size=size,
                root=root,
                candidate_symbols=candidate_syms,
                behavior_symbols={
                    repr(behavior): symbol
                    for behavior, symbol in behavior_syms.items()
                },
                goals=[list(behavior) for behavior in universe],
                edges=[list(edge) for edge in sorted(edges)],
                pairs=[list(pair) for pair in pairs],
                distances=matrix,
            ),
        )
