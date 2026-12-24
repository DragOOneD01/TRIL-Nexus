"""NEXUS-039 Core: Frozen HRL Frontier (`nexus009` / `006` / `007`) + Academy Conjunction Engine.

Reuses TRIL's validated frozen HRL Frontier checkpoints (0 new parameters, 0 weight updates)
to solve both:
  1. Academy rule-branch conjunction worlds (`candidate -> branch -> binding`)
  2. Autonomous multi-step capability composition (`NEXUS-021R1` Composer style).
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import random
from types import SimpleNamespace
from typing import Any

import torch
import nexus009 as r9

ROOT = Path(__file__).resolve().parent
SYMS = tuple("ABCDEFGHIJKLMNOP")


def digest_obj(obj: Any) -> str:
    return hashlib.sha256(repr(obj).encode("utf-8")).hexdigest()


class FrozenFrontierEngine:
    """Wrapper around TRIL's exact frozen HRL Frontier (`core`, `head`, `controller`)."""

    def __init__(self, device: str = "cuda", checkpoints: Path = ROOT / "runs", seed: int = 3901):
        self.device = r9.device_for(device)
        r9.setup(seed, self.device, threads=2)
        args = SimpleNamespace(small=False, audit_only=False, checkpoints=checkpoints)
        self.models, self.hashes, _ = r9.load_models(args, self.device)
        for m in self.models.values():
            m.eval().requires_grad_(False)
        self.threshold = r9.REF["thresholds"]["learned"]
        self.unreach = int(r9.r7.UNREACH)
        self.abstain = int(r9.r006.ABSTAIN)
        self.calls = 0

    @torch.no_grad()
    def distances(
        self,
        edges: tuple[tuple[str, str], ...],
        pairs: list[tuple[str, str]],
        size: int,
        case_id: str = "nexus039",
        batch_size: int = 64,
    ) -> list[int]:
        """Compute neural HRL Frontier distances for every (start, goal) pair."""
        if not pairs:
            return []
        jobs = [r9.r7.Input(case_id, edges, s, g, "epistemic", size, "base") for s, g in pairs]
        cache = r9.r7.encode(self.models["core"], jobs, self.device, 8)
        data = r9.r006.transitions(self.models["head"], jobs, cache, self.device, batch_size)
        out: list[int] = []
        for i in range(0, len(jobs), batch_size):
            p, _, _, cc = r9.r006.rollout(
                tuple(x[i : i + batch_size] for x in data),
                "learned",
                self.models["controller"],
                self.threshold,
                15,
                self.device,
            )
            out.extend(int(a) for a in p)
            self.calls += int(cc)
        return out

    def eval_academy_worlds(
        self,
        worlds: list[dict[str, Any]],
        options: list[str],
    ) -> tuple[str | None, dict[str, Any]]:
        """Evaluate Academy 2-hop conjunction worlds (`candidate -> branch -> binding`) via HRL Frontier.

        A candidate is accepted by a world iff HRL Frontier predicts EVERY goal in that world
        is reachable (`distance != UNREACH and distance != ABSTAIN`) from that candidate.
        """
        winners: set[str] = set()
        trace: list[dict[str, Any]] = []
        for wi, w in enumerate(worlds):
            cs = w["candidates"]
            gs = w["goals"]
            edges = w["edges"]
            size = w["size"]
            pairs = [(c, g) for c in cs for g in gs]
            dists = self.distances(edges, pairs, size, case_id=f"acad-{wi}")
            idx = 0
            world_hits: list[str] = []
            for ci, c in enumerate(cs):
                ok = True
                for _ in gs:
                    d = dists[idx]
                    idx += 1
                    if d == self.unreach or d == self.abstain or d <= 0:
                        ok = False
                if ok:
                    opt = options[ci]
                    winners.add(opt)
                    world_hits.append(opt)
            trace.append({"world": wi, "hits": world_hits})

        if len(winners) == 1:
            return next(iter(winners)), {"winners": sorted(winners), "worlds": len(worlds), "trace": trace}
        return None, {"winners": sorted(winners), "worlds": len(worlds), "trace": trace}


def build_academy_world(
    options: list[str],
    branch_output: str,
    branch_when: dict[str, str],
    bindings: dict[str, str],
    seed_key: str,
) -> dict[str, Any]:
    """Build one exact Academy conjunction graph (`candidate -> branch -> binding`) for HRL Frontier.

    Follows the exact topology of `nexus_academy_learn.py` lines 57-72:
    Python never checks whether `branch_when` matches `bindings`; it builds the graph for EVERY
    rule branch and lets HRL Frontier decide which candidate reaches all observed bindings!
    """
    tokens = sorted({(k, v) for k, v in bindings.items()} | {(k, v) for k, v in branch_when.items()})
    used = len(options) + 2 + len(tokens)
    if used > 16:
        raise ValueError(f"Academy world exceeds 16-node Frontier capacity: {used}")
    syms = list(SYMS)
    random.Random(int(digest_obj(seed_key)[:12], 16)).shuffle(syms)
    cs = syms[: len(options)]
    root, branch = syms[len(options)], syms[len(options) + 1]
    nodes = dict(zip(tokens, syms[len(options) + 2 : used]))

    # Root connects to all nodes (padding up to supported Frontier size in {6,8,12,16}).
    edges: set[tuple[str, str]] = {(root, x) for x in [*cs, branch, *nodes.values()]}
    size = next(n for n in (6, 8, 12, 16) if n >= used)
    edges.update((root, v) for v in syms[used:size])

    # Candidate -> branch ONLY for the candidate matching this branch's declared output.
    for c, opt in zip(cs, options):
        if opt == branch_output:
            edges.add((c, branch))

    # Branch -> binding condition nodes (unconstrained keys act as wildcards matching observed binding).
    for k, v in bindings.items():
        cond = branch_when.get(k, v)
        edges.add((branch, nodes[(k, cond)]))

    goals = [nodes[(k, v)] for k, v in sorted(bindings.items())]
    return {
        "edges": tuple(sorted(edges)),
        "candidates": cs,
        "goals": goals,
        "size": size,
    }
