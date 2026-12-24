"""Paired native displacements measured around the validated Phase A hooks."""

from collections import defaultdict
from statistics import median

import torch

import nexus019r1 as geometry


def compare_delta(first, second):
    a, b = first.flatten().double(), second.flatten().double()
    na, nb = float(a.norm()), float(b.norm())
    difference = float((a - b).norm())
    scale = max(na, nb)
    return dict(first_norm=na, second_norm=nb, difference_norm=difference,
                relative_difference=difference / scale if scale else None,
                cosine=float(a.dot(b) / (na * nb)) if na and nb else None)


def summarize(rows, key, metrics):
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    summary = {}
    for name, group in sorted(groups.items()):
        summary[name] = {}
        for metric in metrics:
            values = [item[metric] for item in group if item[metric] is not None]
            summary[name][metric] = dict(defined=len(values), total=len(group),
                                         median=median(values) if values else None,
                                         maximum=max(values) if values else None)
    return summary


@torch.no_grad()
def rectangle_geometry(rt, rows):
    donors = {tuple(row['pair']): tuple(row['donors']) for row in rows}
    corners = set(donors)
    for a, b in donors:
        u, v = donors[a, b]
        corners.update(((a, v), (u, b), (u, v)))
    latent = geometry.encode(rt.r6, sorted(corners), rt.d, rt.a.batch)['last']
    head = rt.models['head'].encoder
    pairs = sorted(latent)
    vectors = torch.stack([latent[pair] for pair in pairs]).to(rt.d)
    encoded = dict(zip(pairs, head(vectors).cpu()))
    observations = []
    for lane, bank in (('r6_memory', latent), ('frontier_edge_slot', encoded)):
        if not all(torch.isfinite(vector).all().item() for vector in bank.values()):
            raise FloatingPointError(f'Nonfinite rectangle geometry in {lane}')
        reconstructions = geometry.rectangles(bank, donors, donors)
        for a, b in sorted(donors):
            u, v = donors[a, b]
            ab, av, ub, uv = (bank[edge].float() for edge in ((a, b), (a, v), (u, b), (u, v)))
            for kind, first, second in (
                ('source', av - uv, ab - ub),
                ('destination', ub - uv, ab - av),
                ('joint', ab - uv, reconstructions[a, b].float() - uv),
            ):
                observations.append(dict(lane=lane, kind=kind, pair=[a, b], donors=[u, v],
                                         group=f'{lane}/{kind}', **compare_delta(first, second)))
    metrics = ('cosine', 'relative_difference', 'difference_norm')
    return dict(observations=observations, summary=summarize(observations, 'group', metrics))


def displacements(tensors):
    """Matched counterfactual minus scaffold at each native activation stage."""
    dx = {}
    for stage, name in (('r6_logits', 'r6_logits'), ('frontier_slot', 'frontier_slots'),
                        ('frontier_adjacency', 'frontier_adjacencies')):
        bank = tensors[name]
        dx[stage] = bank['matched_counterfactual'] - bank['alignment_disabled']
    return dx


def context_geometry(by_key):
    observations = []
    for key, entries in sorted(by_key.items()):
        baseline = entries['base']
        for context in ('reordered', 'extra_distractors'):
            for stage, base in baseline.items():
                observations.append(dict(semantic_key=key, context=context, stage=stage,
                                         group=f'{stage}/{context}',
                                         **compare_delta(base, entries[context][stage])))
    metrics = ('cosine', 'relative_difference', 'difference_norm')
    return dict(observations=observations, summary=summarize(observations, 'group', metrics))
