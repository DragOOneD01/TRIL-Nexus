"""NEXUS-128 candidate-local anchor→goal relational utility graph.

For each candidate h, C evidence (compression anchors) are direct candidate
neighbors, while B evidence (newly accessible behaviors) are goals reachable
only through multi-hop public-probe behavior relations (S, doubling, add with
public leaves). HRL Frontier predicts reachability from candidate to each
candidate-owned B goal; most HRL-reachable B goals selects across candidates.
No cross-candidate domination: goals belong to the same candidate's B set.
"""

import hashlib
import random
from collections import deque

from nexus039_frontier_core import SYMS
from relational127 import public_leaf_behaviors


def build_local_graph(anchor_behaviors, goal_behaviors, seed_library, seed_mem):
    leaves = public_leaf_behaviors(seed_library, seed_mem)
    nodes = sorted(set(anchor_behaviors) | set(goal_behaviors), key=repr)
    node_set = set(nodes)
    relations = []
    for left in nodes:
        candidates = []
        successor = tuple(value + 1 for value in left)
        if successor in node_set and successor != left:
            candidates.append(successor)
        doubled = tuple(value * 2 for value in left)
        if doubled in node_set and doubled != left:
            candidates.append(doubled)
        for leaf in leaves:
            added = tuple(a + b for a, b in zip(left, leaf))
            if added in node_set and added != left:
                candidates.append(added)
        for right in sorted(set(candidates), key=repr):
            relations.append((left, right))
    relations = sorted(set(relations), key=repr)
    return dict(
        behavior_nodes=nodes,
        anchors=sorted(anchor_behaviors, key=repr),
        goals=sorted(goal_behaviors, key=repr),
        leaf_behaviors=leaves,
        relation_edges=relations,
    )


class LocalRelationalSelector:
    def __init__(self, frontier_selector):
        self.selector = frontier_selector
        self.engine = frontier_selector.engine

    def bfs_witness_count(self, anchors, goals, relations):
        adjacency = {}
        for left, right in relations:
            adjacency.setdefault(left, set()).add(right)
        seen = set(anchors)
        queue = deque(anchors)
        while queue:
            node = queue.popleft()
            for nxt in adjacency.get(node, ()):
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append(nxt)
        return len(seen & set(goals))

    def evaluate_candidate(self, candidate_info, case_id, permutation_seed=0):
        anchors = candidate_info['anchors']
        goals = candidate_info['goals']
        relations = candidate_info['relations']
        nodes = sorted(set(anchors) | set(goals), key=repr)
        n_used = 1 + 1 + len(nodes)
        if n_used > 16:
            raise ValueError(f'Local graph exceeds 16-node Frontier capacity: {n_used}')
        size = next(v for v in (6, 8, 12, 16) if v >= n_used)
        seed_key = hashlib.sha256(
            f'NEXUS128:{case_id}:{candidate_info["candidate_index"]}:{permutation_seed}:'.encode('utf-8')
            + repr(nodes).encode('utf-8')
        ).hexdigest()
        rng = random.Random(int(seed_key[:12], 16))
        syms = list(SYMS)
        rng.shuffle(syms)
        root = syms[0]
        candidate_symbol = syms[1]
        node_symbols = {behavior: syms[2 + i] for i, behavior in enumerate(nodes)}
        edges = set()
        for sym in syms[:size]:
            if sym != root:
                edges.add((root, sym))
        for anchor in anchors:
            edges.add((candidate_symbol, node_symbols[anchor]))
        for left, right in relations:
            edges.add((node_symbols[left], node_symbols[right]))
        pairs = [(candidate_symbol, node_symbols[goal]) for goal in goals]
        calls_before = self.engine.calls
        distances = self.engine.distances(
            tuple(sorted(edges)), pairs, size,
            case_id=f'NEXUS128:{case_id}:{candidate_info["candidate_index"]}:{permutation_seed}')
        calls_delta = self.engine.calls - calls_before
        reachable = 0
        for distance in distances:
            d = int(distance)
            if d != self.engine.unreach and d != self.engine.abstain and d > 0:
                reachable += 1
        bfs = self.bfs_witness_count(anchors, goals, relations)
        return dict(
            candidate_index=candidate_info['candidate_index'],
            candidate_ast=candidate_info['ast'],
            anchors_count=len(anchors),
            goals_count=len(goals),
            relation_edges=len(relations),
            reachable_goals=reachable,
            direct_witness_goals=0,
            bfs_witness_goals=bfs,
            bfs_matches_hrl=(reachable == bfs),
            calls_delta=int(calls_delta),
            distances=[int(d) for d in distances],
            graph=dict(
                size=size,
                root=root,
                candidate_symbol=candidate_symbol,
                node_symbols={repr(k): v for k, v in node_symbols.items()},
                edges=[list(edge) for edge in sorted(edges)],
                pairs=[list(pair) for pair in pairs],
            ),
        )

    def select(self, candidate_infos, case_id, permutation_seed=0):
        runs = []
        for info in candidate_infos:
            runs.append(self.evaluate_candidate(
                info, case_id, permutation_seed=permutation_seed))
        counts = [run['reachable_goals'] for run in runs]
        max_count = max(counts) if counts else 0
        if max_count <= 0:
            status = 'HRL_NO_REACHABLE_GOAL'
            selected_index = None
            tie = False
        else:
            best = [i for i, count in enumerate(counts) if count == max_count]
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
            reachable_counts=counts,
            direct_witness_counts=[run['direct_witness_goals'] for run in runs],
            bfs_witness_counts=[run['bfs_witness_goals'] for run in runs],
            max_count=max_count,
            tie=tie,
            runs=runs,
        )
