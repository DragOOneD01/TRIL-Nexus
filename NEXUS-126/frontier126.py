"""NEXUS-126 HRL Frontier reachability over structural evidence graphs.

No candidate utility key, no total-order path-length encoding, and no Python
fallback choice: Python supplies evidence edges (which candidate has which
structural evidence item); frozen HRL Frontier predicts reachability for every
(candidate, evidence-goal) query. The readout selects the candidate with the
largest number of HRL-predicted reachable evidence goals. Ties and zero
reachable evidence produce no selection (no arbitrary Python tie-break).
"""

import hashlib
from pathlib import Path
import random

from nexus039_frontier_core import FrozenFrontierEngine, SYMS


ROOT = Path(__file__).resolve().parents[1]
MAX_GOALS_PER_BATCH = 12


class FrontierEvidenceSelector:
    def __init__(self, device='cuda', checkpoints=None, seed=126001):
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
            graph_capacity=16,
            max_goals_per_batch=MAX_GOALS_PER_BATCH,
        )

    def evaluate(self, evidence_sets, universe, case_id, arm_id):
        """Ask frozen HRL Frontier reachability for every candidate/evidence pair."""
        n = len(evidence_sets)
        if n == 0 or not universe:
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
        batch_limit = min(MAX_GOALS_PER_BATCH, max(1, 15 - n))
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
                f'NEXUS126:{arm_id}:{case_id}:{start}:'.encode('utf-8')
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
                case_id=f'NEXUS126:{case_id}:{arm_id}:{start}')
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
                goals=[goal for goal in goals],
                distances=matrix,
                calls_delta=int(calls_delta_batch),
                edges=[list(edge) for edge in sorted(edges)],
            ))
        calls_delta = self.engine.calls - calls_before
        max_count = max(reachable) if reachable else 0
        if max_count == 0:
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
