"""Phase E diagnostics on the original 019R1 / R7 / 006 interfaces."""

import torch

from alignment import SYMBOLS, translated_aliases
import nexus007 as binding
import nexus019r1 as geometry


@torch.no_grad()
def native_bank(rt, pairs):
    pairs = sorted(set(pairs))
    if not pairs:
        return {}
    memory = geometry.encode(rt.r6, pairs, rt.d, rt.a.batch)['last']
    raw = torch.stack([memory[pair] for pair in pairs]).to(rt.d)
    encoded = rt.models['head'].encoder(raw).cpu()
    if not torch.isfinite(encoded).all().item():
        raise FloatingPointError('Nonfinite 019R1 native references')
    return dict(zip(pairs, encoded))


@torch.no_grad()
def binding_evidence(rt, tokens, candidates):
    jobs, targets, widths = [], [], []
    for candidate, aliases, _ in candidates:
        pairs = [translated_aliases(tokens, aliases, edge) for edge in candidate['edges']]
        typed = tuple(('R', src, dst) for src, dst in pairs)
        widths.append(len(typed))
        for _, src, dst in typed:
            jobs.append(binding.Input('083R2E-binding', typed, src, 'forward', 'R', 'base'))
            targets.append(SYMBOLS.index(dst))
    ids = torch.tensor([ord(x) for x in SYMBOLS], device=rt.d)
    score = binding.typed_logits(rt.models['core'], jobs, rt.d).index_select(-1, ids).softmax(-1)
    values = score[torch.arange(len(jobs), device=rt.d), torch.tensor(targets, device=rt.d)].cpu()
    return [float(part.mean()) for part in torch.split(values, widths)]


@torch.no_grad()
def slot_evidence(rt, tokens, candidates, vectors):
    head = rt.models['head']
    sizes = [len(c['edges']) for c, _, _ in candidates]
    raw = torch.cat(vectors).to(rt.d)
    probabilities = head.endpoints(raw).reshape(len(raw), 2, len(SYMBOLS)).softmax(-1).cpu()
    targets = [tuple(SYMBOLS.index(x) for x in translated_aliases(tokens, aliases, edge))
               for candidate, aliases, _ in candidates for edge in candidate['edges']]
    target_tensor = torch.tensor(targets)
    mass = probabilities.gather(-1, target_tensor.unsqueeze(-1)).squeeze(-1).mean(-1)
    return [float(part.mean()) for part in torch.split(mass, sizes)]


@torch.no_grad()
def execute(rt, tokens, candidate, aliases, vectors=None):
    """The scaffold carries the query, slot count, and dummy edges only."""
    frontier = rt.r9.r006
    head = rt.models['head']
    n = len(candidate['edges'])
    start, goal = translated_aliases(tokens, aliases, candidate['query'][:2])
    hop_bound = candidate['query'][2]
    if not 1 <= n <= 3 or 'P' in (start, goal):
        raise ValueError('Invalid native diagnostic scaffold')
    dummy = tuple((SYMBOLS[i], 'P') for i in range(n))
    query = rt.r9.r7.Input('083R2E', dummy, start, goal, 'epistemic', rt.r9.r7.N, 'base')
    # A dummy graph is constant at a given slot count and never contains a
    # candidate's typed edges. Cache only the native encoding of that scaffold.
    cache = getattr(rt, '_phase_e_scaffolds', None)
    if cache is None:
        cache = {}
        rt._phase_e_scaffolds = cache
    if dummy not in cache:
        cache.update(rt.r9.r7.encode(rt.models['core'], [query], rt.d, 1))
    calls = 0

    def inject(_module, _args, state):
        nonlocal calls
        calls += 1
        if tuple(state.shape) != (1, n, 128):
            raise RuntimeError(f'Unexpected R7 slot tensor {state.shape}')
        if vectors is None:
            return state
        if vectors.shape != (n, 128) or not torch.isfinite(vectors).all().item():
            raise ValueError('Invalid candidate slot activation')
        return vectors.to(device=state.device, dtype=state.dtype).unsqueeze(0)

    with head.encoder.register_forward_hook(inject):
        adjacency, source, target = frontier.transitions(head, [query], cache, rt.d, 1)
    if calls != 1:
        raise RuntimeError('Native injection hook was not exercised exactly once')
    dist, steps, reason, controller = frontier.rollout(
        (adjacency, source, target), 'learned', rt.models['controller'], rt.threshold, frontier.H, rt.d)
    observed = int(dist[0])
    if 0 < observed <= hop_bound:
        outcome = dict(status='ANSWER', distance=observed)
    elif observed == frontier.ABSTAIN or not candidate['complete'] or observed == 0:
        outcome = dict(status='UNRESOLVED', distance=None)
    else:
        outcome = dict(status='UNREACHABLE', distance=None)
    return outcome, dict(distance=observed, steps=int(steps[0]), reason=int(reason[0]),
                         controller_calls=controller, injection=vectors is not None, query=[start, goal],
                         bound=hop_bound, scaffold=dummy)
