"""NEXUS-125 frozen HRL Frontier utility-selection adapter.

Uses the existing frozen HRL Frontier checkpoints through
`nexus039_frontier_core.FrozenFrontierEngine` (R7/R006 reachability). Python
computes observable decision-time utility profiles; the graph topology encodes
their candidate ranking as path lengths, and the frozen HRL Frontier predicts
reachability distances from each candidate capability node to the goal node.
The selected candidate is the one with minimum predicted reachable distance;
there is no Python fallback if Frontier reports no reachable candidate.

No new parameters, no weight updates, no external LLM.
"""

import hashlib
from pathlib import Path
import random

from nexus039_frontier_core import FrozenFrontierEngine, SYMS


ROOT = Path(__file__).resolve().parents[1]


class FrontierUtilitySelector:
    def __init__(self, device='cuda', checkpoints=None, seed=125001):
        self.seed = int(seed)
        self.engine = FrozenFrontierEngine(
            device=device,
            checkpoints=Path(checkpoints) if checkpoints is not None else ROOT / 'runs',
            seed=self.seed,
        )

    def config(self):
        hashes = getattr(self.engine, 'hashes', {})
        return dict(
            engine='nexus039_frontier_core.FrozenFrontierEngine',
            device=str(self.engine.device),
            threshold=self.engine.threshold,
            unreach=int(self.engine.unreach),
            abstain=int(self.engine.abstain),
            checkpoint_hashes={str(k): str(v) for k, v in hashes.items()},
            frozen=True,
            new_parameters=0,
            weight_updates=0,
        )

    def select(self, profiles, case_id):
        """Select among candidate profiles using frozen HRL Frontier distances."""
        if not profiles:
            return dict(
                selected_profile_index=None,
                status='NO_CANDIDATES',
                distances=[],
                pairs=[],
                graph=dict(nodes=[], edges=[]),
                calls_delta=0,
            )
        ordered = sorted(
            range(len(profiles)),
            key=lambda i: (tuple(profiles[i]['utility_key']),
                           repr(profiles[i]['candidate']['ast'])),
        )
        n = len(ordered)
        used = 2 * n + 2
        if used > 16:
            raise ValueError(f'Too many candidates for HRL Frontier graph: {n}')
        size = next(v for v in (6, 8, 12, 16) if v >= used)
        seed_key = hashlib.sha256(
            f'NEXUS125:{case_id}:{n}:'.encode('utf-8')
            + repr([profiles[i]['utility_key'] for i in ordered]).encode('utf-8')
        ).hexdigest()
        rng = random.Random(int(seed_key[:12], 16))
        syms = list(SYMS)
        rng.shuffle(syms)
        root = syms[0]
        candidate_syms = syms[1:1 + n]
        tier_syms = syms[1 + n:1 + 2 * n]
        goal = syms[1 + 2 * n]
        edges = set()
        for sym in syms[:size]:
            if sym != root:
                edges.add((root, sym))
        for rank in range(n):
            edges.add((candidate_syms[rank], tier_syms[rank]))
            if rank == 0:
                edges.add((tier_syms[rank], goal))
            else:
                edges.add((tier_syms[rank], tier_syms[rank - 1]))
        pairs = [(candidate_syms[rank], goal) for rank in range(n)]
        calls_before = self.engine.calls
        distances = self.engine.distances(
            tuple(sorted(edges)), pairs, size,
            case_id=f'NEXUS125:{case_id}')
        calls_delta = self.engine.calls - calls_before
        reachable = []
        for rank, distance in enumerate(distances):
            if distance == self.engine.unreach or distance == self.engine.abstain:
                continue
            if distance <= 0:
                continue
            reachable.append((rank, int(distance)))
        result = dict(
            ordered_profile_indices=ordered,
            candidate_symbols=candidate_syms,
            goal_symbol=goal,
            distances=[int(d) for d in distances],
            unreachable=int(self.engine.unreach),
            abstain=int(self.engine.abstain),
            calls_delta=int(calls_delta),
            pairs=[list(pair) for pair in pairs],
            graph=dict(
                size=size,
                root=root,
                nodes=syms[:size],
                edges=[list(edge) for edge in sorted(edges)],
            ),
        )
        if not reachable:
            result.update(
                selected_profile_index=None,
                selected_rank=None,
                selected_symbol=None,
                status='HRL_NO_REACHABLE_CANDIDATE',
                tie=False,
            )
            return result
        best_distance = min(distance for _, distance in reachable)
        best = [(rank, distance) for rank, distance in reachable
                if distance == best_distance]
        selected_rank, selected_distance = best[0]
        original_index = ordered[selected_rank]
        result.update(
            selected_profile_index=original_index,
            selected_rank=selected_rank,
            selected_symbol=candidate_syms[selected_rank],
            selected_distance=int(selected_distance),
            tie=len(best) > 1,
            status='HRL_SELECTED',
        )
        return result
