"""Original R6 and R7/006 execution with two distinct injection points."""

from unittest.mock import patch

import torch

import nexus019r1 as geometry


def cases_to_r6(rows, graph):
    return [geometry.native(tuple(map(tuple, row[graph])), row['query'], row['direction'], row['hops'])
            for row in rows]


def capture_r6(rt, queries, slots):
    original = rt.r6.run_blocks
    captured = []
    size = len(queries[0].edges)

    def observe(x, lo, hi):
        state = original(x, lo, hi)
        if not captured:
            if (lo, hi) != (0, 2) or tuple(state.shape[::2]) != (len(queries) * size, 1024):
                raise RuntimeError(f'Unexpected R6 memory activation shape {state.shape}')
            captured.append(torch.stack([state[i * size + slot, -1]
                                         for i, slot in enumerate(slots)]).cpu())
        return state

    with patch.object(rt.r6, 'run_blocks', observe):
        logits = geometry.rollout(rt.r6, queries, rt.d, rt.arm)
    if not captured:
        raise RuntimeError('R6 memory activation was not captured')
    return logits, captured[0]


def frontier_run(rt, queries, cache, slots, replacement=None):
    frontier = rt.r9.r006
    head = rt.models['head']
    captured = []

    def observe(_module, _args, state):
        expected = (len(queries), len(queries[0].edges), 128)
        if tuple(state.shape) != expected:
            raise RuntimeError(f'Unexpected R7 activation shape {state.shape}, expected {expected}')
        if replacement is not None:
            state = state.clone()
            values = replacement.to(device=state.device, dtype=state.dtype)
            for i, slot in enumerate(slots):
                state[i, slot].copy_(values[i])
        captured.append(torch.stack([state[i, slot] for i, slot in enumerate(slots)]).cpu())
        return state

    with head.encoder.register_forward_hook(observe):
        adjacency, start, goal = frontier.transitions(head, queries, cache, rt.d, len(queries))
    if len(captured) != 1:
        raise RuntimeError(f'Expected one R7 encoder call, observed {len(captured)}')
    distance, steps, reason, calls = frontier.rollout(
        (adjacency, start, goal), 'learned', rt.models['controller'], rt.threshold, frontier.H, rt.d)
    return dict(distance=distance.tolist(), steps=steps.tolist(), reason=reason.tolist(),
                controller_calls=calls, frontier_steps=int(steps.sum())), captured[0], adjacency


@torch.no_grad()
def collect(rt, rows):
    slots = [row['slot'] for row in rows]
    target_edges = [tuple(row['native_reference'][slot]) for row, slot in zip(rows, slots)]
    donors = {edge: tuple(row['donors']) for edge, row in zip(target_edges, rows)}
    for row, edge, slot in zip(rows, target_edges, slots):
        scaffold = [tuple(pair) for pair in row['scaffold']]
        reference = [tuple(pair) for pair in row['native_reference']]
        if edge in scaffold or [i for i, x in enumerate(zip(scaffold, reference))
                                if x[0] != x[1]] != [slot]:
            raise ValueError(f'Non-counterfactual scaffold for {row["id"]}')
    pairs = set(target_edges)
    for a, b in target_edges:
        u, v = donors[a, b]
        pairs.update(((a, v), (u, b), (u, v), (b, a)))
    pairs.update(tuple(row['shuffled_relation']) for row in rows)
    bank = geometry.encode(rt.r6, sorted(pairs), rt.d, rt.a.batch)['last']
    reconstructed = geometry.rectangles(bank, target_edges, donors)
    ordinary = cases_to_r6(rows, 'native_reference')
    scaffold = cases_to_r6(rows, 'scaffold')
    r6_original, r6_exact = capture_r6(rt, ordinary, slots)
    activations = dict(
        exact=r6_exact,
        rectangle=torch.stack([reconstructed[edge] for edge in target_edges]),
        swapped=torch.stack([bank[b, a] for a, b in target_edges]),
        shuffled=torch.stack([bank[tuple(row['shuffled_relation'])] for row in rows]),
    )
    # 019R1 can reinject into exactly the same slot without computing future hop states.
    r6 = {'native_original': r6_original,
          'alignment_disabled': geometry.rollout(rt.r6, scaffold, rt.d, rt.arm)}
    for name, context, patch in (
        ('exact_reinjection', ordinary, activations['exact']),
        ('matched_counterfactual', scaffold, activations['exact']),
        ('cartographic_reconstruction', scaffold, activations['rectangle']),
        ('swapped_roles', scaffold, activations['swapped']),
        ('shuffled', scaffold, activations['shuffled']),
    ):
        r6[name] = geometry.rollout(rt.r6, context, rt.d, rt.arm, patch, slots)

    # R7/006 takes explicit public start and goal. The only modified input is
    # a latent edge slot. Goal selection from language is outside Phase A.
    r7 = rt.r9.r7
    queries = {}
    caches = {}
    for key in ('native_reference', 'scaffold'):
        group = [r7.Input(row['id'], tuple(map(tuple, row[key])), row['start'], row['goal'],
                          'epistemic', r7.N, 'base') for row in rows]
        queries[key] = group
        caches[key] = r7.encode(rt.models['core'], group, rt.d, rt.a.batch)

    frontier = {}
    frontier_states = {}
    adjacencies = {}

    def run(name, context, patch=None):
        frontier[name], frontier_states[name], adjacencies[name] = frontier_run(
            rt, queries[context], caches[context], slots, patch)

    run('native_original', 'native_reference')
    run('alignment_disabled', 'scaffold')
    original = frontier_states['native_original']
    run('exact_reinjection', 'native_reference', original)
    run('matched_counterfactual', 'scaffold', original)
    for condition, source in (('cartographic_reconstruction', 'rectangle'),
                              ('swapped_roles', 'swapped'), ('shuffled', 'shuffled')):
        raw = activations[source].to(device=rt.d, dtype=original.dtype)
        patch = rt.models['head'].encoder(raw).cpu()
        run(condition, 'scaffold', patch)
    if not all(torch.isfinite(tensor).all().item()
               for tensor in (*r6.values(), *frontier_states.values(), *adjacencies.values())):
        raise FloatingPointError('Nonfinite activations or native logits')

    traces = dict(
        cases=[row['id'] for row in rows],
        r6={name: [[geometry.token(x) for x in ids] for ids in logits.argmax(-1).tolist()]
            for name, logits in r6.items()},
        r6_max_logit_delta={name: (logits-r6['native_original']).abs().amax(dim=(1, 2)).tolist()
                            for name, logits in r6.items()},
        frontier=frontier,
        frontier_max_adjacency_delta={
            name: (value-adjacencies['native_original']).abs().amax(dim=(1, 2)).tolist()
            for name, value in adjacencies.items()},
    )
    tensors = dict(r6_activations=activations, r6_logits=r6, frontier_slots=frontier_states,
                   frontier_adjacencies=adjacencies)
    return traces, tensors
