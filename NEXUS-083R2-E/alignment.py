"""Fixed-budget affine diagnostics on frozen token and native slot activations."""

import random

import torch
from torch.nn.functional import normalize, one_hot

CHANNELS = ('ordered_lexical', 'contextual')
SYMBOLS = 'ABCDEFGHIJKLMNOP'
SEED = 83071


def affine(x, y, penalty=1.0):
    a, b = torch.stack(x).double(), torch.stack(y).double()
    mean, bias = a.mean(0), b.mean(0)
    a = a - mean
    gram = a.T @ a
    gram.diagonal().add_(penalty)
    weights = torch.linalg.solve(gram, a.T @ (b - bias))
    return dict(mean=mean.float(), bias=bias.float(), weights=weights.float())


def apply(fit, x):
    return (x - fit['mean']) @ fit['weights'] + fit['bias']


def local(record, channel):
    x = normalize(record[channel].float(), dim=-1)
    n = len(x)
    nearby = torch.stack([x[max(i-2, 0):i+3].mean(0) for i in range(n)])
    position = torch.linspace(0, 1, n)
    return torch.cat((x, nearby, position[:, None]), dim=-1)


def global_features(record, channel):
    x = normalize(record[channel].float(), dim=-1)
    return torch.cat([part.mean(0) for part in torch.tensor_split(x, 4)])


def pair_features(states, a, b):
    x, y = states[a], states[b]
    distance = (b-a) / max(1, len(states)-1)
    return torch.cat((x, y, x*y, x.new_tensor([distance, abs(distance)])))


def oracle_positions(spans):
    edges = [(spans[f'edge{i}_source'], spans[f'edge{i}_destination'])
             for i in range(sum(k.startswith('edge') for k in spans) // 2)]
    return edges, (spans['query_source'], spans['query_destination'])


def alias_map(tokens, occurrences):
    names = sorted({tokens[i].casefold() for i in occurrences})
    # Reserve P for the dummy native scaffold.
    if len(names) >= len(SYMBOLS):
        return None
    return dict(zip(names, SYMBOLS))


def translated_aliases(tokens, aliases, edge):
    return tuple(aliases[tokens[i].casefold()] for i in edge)


def slot_features(record, channel, edge, alias, variant='combined'):
    addresses = one_hot(torch.tensor([SYMBOLS.index(x) for x in alias]), len(SYMBOLS)).flatten().float()
    if variant == 'address':
        return addresses
    if variant == 'pooled':
        return normalize(record['pooled_control'].float(), dim=0)
    token = normalize(record[channel][list(edge)].float(), dim=1).flatten()
    if variant == 'pure':
        return token
    return torch.cat((token, addresses))


def teach(observations, refs, reference_bank):
    model = {'discovery': {}, 'projections': {}}
    for channel in CHANNELS:
        local_x, local_y, pair_x, pair_y, global_x, global_y = ([] for _ in range(6))
        for row in refs:
            record = observations[row['id']]
            edges, query = oracle_positions(row['spans'])
            states = local(record, channel)
            targets = torch.zeros(len(states), 5)
            for a, b in edges:
                targets[a, 0], targets[b, 1] = 1., 1.
            targets[query[0], 2], targets[query[1], 3] = 1., 1.
            addressable = set(row['spans'].values())
            targets[list(addressable), 4] = 1.
            local_x.extend(states)
            local_y.extend(targets)
            names = record['tokens']
            global_x.append(global_features(record, channel))
            global_y.append(torch.tensor([len(edges), row['query'][2], int(row['complete']),
                                          len({names[i].casefold() for i in addressable})]))
            actual = set(edges)
            for a, b in edges:
                pair_x.append(pair_features(states, a, b))
                pair_y.append(torch.tensor([1.]))
                for c, d in sorted({(b,a), (a,query[1]), (query[0],b), *edges[1:]} - actual):
                    if c != d:
                        pair_x.append(pair_features(states, c, d))
                        pair_y.append(torch.tensor([0.]))
        model['discovery'][channel] = dict(local=affine(local_x, local_y), pair=affine(pair_x, pair_y),
                                          global_=affine(global_x, global_y))
    for name, channel, variant in (
        ('contextual', 'contextual', 'combined'), ('ordered_lexical', 'ordered_lexical', 'combined'),
        ('contextual_only', 'contextual', 'pure'), ('address_only', 'contextual', 'address'),
        ('pooled', 'contextual', 'pooled'), ('shuffled', 'contextual', 'combined'),
    ):
        x, y = [], []
        for row in refs:
            record = observations[row['id']]
            edges, _ = oracle_positions(row['spans'])
            tokens = record['tokens']
            aliases = alias_map(tokens, row['spans'].values())
            for edge in edges:
                alias = translated_aliases(tokens, aliases, edge)
                x.append(slot_features(record, channel, edge, alias, variant))
                y.append(reference_bank[alias])
        if name == 'shuffled':
            order = list(range(len(y)))
            random.Random(SEED).shuffle(order)
            y = [y[i] for i in order]
        model['projections'][name] = dict(fit=affine(x, y), channel=channel, variant=variant)
    baseline = model['projections']['contextual']['fit']
    rng = torch.Generator().manual_seed(SEED)
    random_weights = torch.randn(baseline['weights'].shape, generator=rng)
    random_weights *= baseline['weights'].norm() / random_weights.norm()
    model['projections']['random'] = dict(
        fit={**baseline, 'weights': random_weights}, channel='contextual', variant='combined')
    return model


def proposal(record, fit, channel, spans=None):
    tokens = record['tokens']
    states = local(record, channel)
    scores = apply(fit['local'], states)
    raw = apply(fit['global_'], global_features(record, channel))
    count = min(3, max(1, round(float(raw[0]))))
    hops = 1 if raw[1] < 1.5 else 2
    complete = bool(raw[2] >= .5)
    if spans is not None:
        edges, query = oracle_positions(spans)
        return [(dict(edges=edges, query=(*query, hops), complete=complete),
                 alias_map(tokens, spans.values()), 0.)]

    q_start = int(scores[:, 2].argmax())
    q_goals = [int(i) for i in scores[:, 3].argsort(descending=True)
               if tokens[int(i)].casefold() != tokens[q_start].casefold()][:2]
    if not q_goals:
        return []
    blocked = {q_start, q_goals[0]}
    sources = [int(i) for i in scores[:, 0].argsort(descending=True) if int(i) not in blocked][:4]
    destinations = [int(i) for i in scores[:, 1].argsort(descending=True) if int(i) not in blocked][:4]
    pairs = [(a, b) for a in sources for b in destinations
             if a != b and tokens[a].casefold() != tokens[b].casefold()]
    ranked = sorted(((float(apply(fit['pair'], pair_features(states, a, b))[0]
                            + scores[a, 0] + scores[b, 1]), a, b)
                     for a, b in pairs), reverse=True)

    def choose(excluded=None):
        edges, confidence, used = [], [], set()
        for value, a, b in ranked:
            if a in used or b in used or (a, b) == excluded:
                continue
            used.update((a, b))
            edges.append((a, b))
            confidence.append(value)
            if len(edges) == count:
                return edges, sum(confidence) / count
        return edges, sum(confidence) / max(1, count) - (count - len(edges))

    edges, value = choose()
    if not edges:
        return []
    alternate, alt_value = choose(edges[0])
    alternatives = [(edges, q_goals[0], value)]
    if alternate:
        alternatives.append((alternate, q_goals[0], alt_value))
    if len(q_goals) > 1:
        alternatives.append((edges, q_goals[1], value + float(scores[q_goals[1], 3] - scores[q_goals[0], 3])))
    address_count = min(8, max(2, round(float(raw[3]))))
    known = {}
    address_scores = scores[:, 4]
    if channel == 'contextual':
        # ENTITY is the historical Academy role at index 1. Treat it as evidence.
        address_scores = address_scores + .1 * (record['native_roles'] == 1).float()
    for i in address_scores.argsort(descending=True).tolist():
        known.setdefault(tokens[i].casefold(), i)
        if len(known) == address_count:
            break
    emission = []
    for edges, goal, confidence in alternatives:
        addresses = [*known.values(), q_start, goal, *(i for edge in edges for i in edge)]
        aliases = alias_map(tokens, addresses)
        if aliases is not None:
            emission.append((dict(edges=edges, query=(q_start, goal, hops), complete=complete),
                             aliases, confidence))
    return emission
