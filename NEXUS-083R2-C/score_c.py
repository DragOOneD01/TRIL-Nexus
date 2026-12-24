"""Offline geometry evaluator. Gold roles never enter the Academy encoder."""

from collections import Counter, defaultdict
from statistics import median

import torch
from torch.nn.functional import cosine_similarity

EPSILON = 1e-6


def cosine(a, b):
    if not a.norm().item() or not b.norm().item():
        return None
    return float(cosine_similarity(a, b, dim=0))


def views(row, record):
    positions = row['spans']
    ordered = ['source1', 'destination1']
    if 'source2' in positions:
        ordered.extend(('source2', 'destination2'))
    sources = [positions[role] for role in ordered if role.startswith('source')]
    destinations = [positions[role] for role in ordered if role.startswith('destination')]
    roles = [positions[role] for role in ordered]
    vectors = {}
    for stage, states in record['stages'].items():
        bins = [v.mean(0) for v in torch.tensor_split(states, 4)]
        vectors[stage] = dict(raw_ordered=torch.cat(bins),
                              oracle_source=states[sources].flatten(),
                              oracle_destination=states[destinations].flatten(),
                              oracle_edges=states[roles].flatten())
    vectors['academy.pool'] = dict(raw_global=record['pooled'])
    return vectors


def paired_values(by_view):
    cross, same_form = [], []
    for side, form in sorted(by_view):
        probe = by_view[side, form]
        equivalent = cosine(probe, by_view[side, 1 - form])
        cross_foil = cosine(probe, by_view[1 - side, 1 - form])
        same_foil = cosine(probe, by_view[1 - side, form])
        if equivalent is not None and cross_foil is not None:
            cross.append(equivalent - cross_foil)
        if equivalent is not None and same_foil is not None:
            same_form.append(equivalent - same_foil)
    delta = cosine(by_view[1, 0] - by_view[0, 0], by_view[1, 1] - by_view[0, 1])
    return cross, same_form, delta


def summarise(margins):
    wins = sum(m > EPSILON for m in margins)
    ties = sum(abs(m) <= EPSILON for m in margins)
    return dict(total=len(margins), wins=wins, ties=ties, losses=len(margins) - wins - ties,
                median_margin=median(margins) if margins else None,
                accuracy_half_ties=(wins + 0.5 * ties) / len(margins) if margins else None)


def native_heads(rows, records, entity_id, arg_id):
    entity = defaultdict(Counter)
    binding = []
    for row in rows:
        record = records[row['id']]
        spans = row['spans']
        for hop, (source, destination) in enumerate(row['edges'], 1):
            for role, name in ((f'source{hop}', source), (f'destination{hop}', destination)):
                if record['tokens'][spans[role]] != name:
                    raise ValueError(f'Sealed occurrence mismatch in {row["id"]} for {role}')
        gold = {i for role, i in spans.items() if not role.startswith('predicate')}
        for stage in ('coarse_roles', 'fine_roles'):
            selected = set(torch.where(record[stage] == entity_id)[0].tolist())
            counts = entity[row['axis'], stage]
            counts.update(correct=len(gold & selected), gold=len(gold), predicted=len(selected))
        if row['axis'] == 'two_hop':
            scores = record['fine_relations'].softmax(-1)[..., arg_id]
            for hop in (1, 2):
                own, other = (spans[f'predicate{x}'] for x in (hop, 3 - hop))
                for role in ('source', 'destination'):
                    mention = spans[f'{role}{hop}']
                    binding.append(float(scores[mention, own] - scores[mention, other]))
    return dict(entity={f'{axis}/{stage}': dict(
        **v, precision=v['correct'] / v['predicted'] if v['predicted'] else None,
        recall=v['correct'] / v['gold'])
                        for (axis, stage), v in sorted(entity.items())},
                two_hop_arg_of_given_reference_spans=summarise(binding))


def evaluate(rows, records, entity_id, arg_id):
    if set(records) != {row['id'] for row in rows} or len(records) != len(rows):
        raise ValueError('Captured observations do not match the sealed references')
    groups = defaultdict(list)
    for row in rows:
        groups[row['group']].append(row)
    extrema = defaultdict(lambda: dict(cross=[], same_form=[], delta=[], checked_groups=0))
    for group in groups.values():
        keys = {(item['meaning'], item['form']) for item in group}
        if keys != {(0, 0), (0, 1), (1, 0), (1, 1)} or len(group) != 4:
            raise ValueError('Malformed matched quartet')
        if len({item['axis'] for item in group}) != 1:
            raise ValueError('Mixed semantic axes in quartet')
        observations = {item['id']: views(item, records[item['id']]) for item in group}
        first = group[0]
        tokens = [records[item['id']]['tokens'] for item in group]
        vocab = sorted({word.casefold() for row in tokens for word in row})
        for item, text in zip(group, tokens):
            counts = Counter(word.casefold() for word in text)
            observations[item['id']]['lexical.bag'] = {
                'raw_global': torch.tensor([counts[word] for word in vocab], dtype=torch.float32)
            }
        for stage, vectors in observations[first['id']].items():
            for view in vectors:
                box = extrema[first['axis'], stage, view]
                matched = {(item['meaning'], item['form']): observations[item['id']][stage][view]
                           for item in group}
                cross, same, delta = paired_values(matched)
                box['cross'].extend(cross)
                box['same_form'].extend(same)
                if delta is not None:
                    box['delta'].append(delta)
                box['checked_groups'] += 1
    return dict(
        geometry={f'{axis}/{stage}/{view}': dict(
            cross_form=summarise(box['cross']), same_form_foil=summarise(box['same_form']),
            delta_cosine_median=median(box['delta']) if box['delta'] else None,
            delta_defined=len(box['delta']), groups=box['checked_groups'])
                  for (axis, stage, view), box in sorted(extrema.items())},
        native_heads=native_heads(rows, records, entity_id, arg_id),
        groups=len(groups), cases=len(rows),
    )
