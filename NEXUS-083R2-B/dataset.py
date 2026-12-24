"""Offline authoring. Neural execution does not import this module."""

import random

import nexus005r7 as r7
import nexus019r1 as geometry

SEED = 83041
CONTEXTS = ('base', 'reordered', 'extra_distractors')
PAIR_COUNT = 12


def build(phase_a, historic):
    seen = {tuple(row['native_reference'][row['slot']]) for row in phase_a}
    seen.update(map(tuple, historic['heldout']))
    study, hold, donors, cases = geometry.manifest(SEED)
    selected = [pair for pair in hold if pair not in seen][:PAIR_COUNT]
    if len(selected) != PAIR_COUNT:
        raise ValueError('Insufficient new target pairs')
    shuffle = dict(zip(selected, selected[5:] + selected[:5]))
    natives, references = [], []
    chosen = {edge: [row for row in cases if row['target'] == edge] for edge in selected}
    for context in CONTEXTS:
        for pair_index, target in enumerate(selected):
            a, b = target
            u, v = donors[target]
            assert {(a, v), (u, b), (u, v)} <= set(study)
            for role_index, case in enumerate(chosen[target]):
                base, gold = case['base_edges'], case['target_edges']
                order = list(range(len(base)))
                order.remove(case['slot'])
                order.insert((pair_index + role_index) % len(base), case['slot'])
                if context == 'reordered':
                    order.reverse()
                slot = order.index(case['slot'])
                base = [base[i] for i in order]
                gold = [gold[i] for i in order]
                if context == 'extra_distractors':
                    used = {vertex for edge in base + gold for vertex in edge}
                    rng = random.Random(SEED + pair_index * 100 + role_index)
                    w, x, y, z = rng.sample(sorted(set(geometry.SYMS) - used), 4)
                    extra = [(w, x), (y, z)]
                    base += extra
                    gold += extra
                start, goal = case['query'], case['expected'][-1]
                if case['direction'] == 'inverse':
                    start, goal = goal, start
                disabled = r7.teacher(base, start)[r7.SYMBOLS.index(goal)]
                distance = r7.teacher(gold, start)[r7.SYMBOLS.index(goal)]
                assert target not in base and gold[slot] == target
                assert [i for i, (x, y) in enumerate(zip(base, gold)) if x != y] == [slot]
                assert distance == 2 and disabled == r7.UNREACH
                key = f'{a}>{b}/{case["kind"]}'
                identity = f'{key}/{context}'
                common = dict(id=identity, semantic_key=key, pair=target, kind=case['kind'], context=context)
                natives.append(dict(**common, slot=slot, query=case['query'], direction=case['direction'],
                                    hops=case['hops'], start=start, goal=goal, scaffold=base, native_reference=gold,
                                    donors=donors[target], shuffled_relation=shuffle[target]))
                references.append(dict(**common, r6_trace=list(case['expected']), frontier_distance=distance,
                                       frontier_disabled_distance=disabled))
    return natives, references
