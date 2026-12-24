"""Offline authoring for Phase A. This module is absent from native inference."""

import random

import nexus005r7 as r7
import nexus019r1 as geometry


def build():
    _, _, donors, cases = geometry.manifest(83033)
    cases = cases[:24]
    order = list(range(len(cases)))
    random.Random(83035).shuffle(order)
    public, grades = [], []
    for row, shuffled in zip(cases, order):
        goal_for_path = row['expected'][-1]
        start, goal = (row['query'], goal_for_path)
        if row['direction'] == 'inverse':
            start, goal = goal, start
        base, target, slot = row['base_edges'], row['target_edges'], row['slot']
        expected = r7.teacher(target, start)[r7.SYMBOLS.index(goal)]
        disabled = r7.teacher(base, start)[r7.SYMBOLS.index(goal)]
        assert expected == 2 and disabled == r7.UNREACH and row['target'] not in base
        assert all(left == right for i, (left, right) in enumerate(zip(base, target)) if i != slot)
        public.append(dict(id=row['id'], kind=row['kind'], scaffold=base, native_reference=target,
                           slot=slot, query=row['query'], direction=row['direction'], hops=row['hops'],
                           start=start, goal=goal, donors=donors[row['target']],
                           shuffled_relation=cases[shuffled]['target']))
        grades.append(dict(id=row['id'], kind=row['kind'], r6_trace=list(row['expected']),
                           frontier_distance=expected, frontier_disabled_distance=disabled))
    return public, grades
