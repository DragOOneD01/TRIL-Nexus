"""Synthetic English lessons and dev material. Never used to answer a request."""

import random

import nexus028 as old
import nexus028r3_contract as contract


QUANTITY_LANGUAGE = {
    'train': {
        'distance': ('A cyclist moves at {a} kilometres per hour for {b} minutes. How many kilometres does the cyclist cover?',
                     'For {b} minutes a ferry keeps a speed of {a} kilometres per hour. Find the distance in kilometres.',
                     'At {a} kilometres per hour, how far in kilometres can a runner travel in {b} hours?'),
        'speed': ('A vehicle travels {a} kilometres in {b} hours. What is its speed in kilometres per hour?',
                  'In {b} hours a shuttle covers {a} kilometres. Give its speed in kilometres per hour.'),
        'duration': ('A boat covers {a} kilometres at {b} kilometres per hour. How many hours does the journey take?',),
        'addition': ('A hiker walks {a} kilometres and then {b} metres. What is the total distance in kilometres?',),
        'two_legs': ('A cyclist moves at {a} kilometres per hour for {b} hours, then at {c} kilometres per hour for {d} hours. What is the total distance in kilometres?',),
        'event_distance': ('A ferry goes past a buoy at {a} kilometres per hour. A horn sounds {b} minutes later. A different boat is {c} kilometres offshore. How many kilometres from the buoy is the ferry when the horn sounds?',),
        'missing': ('A boat travels at {a} kilometres per hour. How far does it go in kilometres? The time in hours is unknown.',
                    'The journey takes {b} hours. Its speed in kilometres per hour is unknown. Find the distance in kilometres.'),
    },
    'dev': {
        'distance': ('A maintenance craft holds {a} kilometres per hour until {b} minutes have elapsed. State the distance in kilometres.',
                     'A rover runs for {b} minutes at {a} kilometres per hour. Give its displacement in kilometres.',
                     'Over {b} hours a robot moves at {a} kilometres per hour. What distance in kilometres has it covered?'),
        'speed': ('The route measures {a} kilometres and requires {b} hours. Give the rate in kilometres per hour.',),
        'duration': ('At a rate of {b} kilometres per hour, a craft must cover {a} kilometres. Give the travel time in hours.',),
        'addition': ('The two route segments measure {a} kilometres and {b} metres respectively. Sum them in kilometres.',),
        'two_legs': ('For its first {b} hours a craft runs at {a} kilometres per hour. Its next {d} hours are at {c} kilometres per hour. Give the combined distance in kilometres.',),
        'event_distance': ('A drone passes a tower at {a} kilometres per hour. A gate closes {b} minutes after that instant. The tower is {c} kilometres from the next hill. At gate closure, give the distance in kilometres that the drone has covered since passing the tower.',),
        'missing': ('The assigned speed is {a} kilometres per hour. Distance in kilometres is requested, but duration in hours is unavailable.',
                    'The elapsed time is {b} hours. Calculate distance in kilometres when the rate in kilometres per hour is supplied.'),
    },
}
ROLE_LANGUAGE = {'train': ('{a} is a {p}, but {b} is a {q}. Which one is a {c}?',
                           '{b} belongs to {q}. {a} belongs to {p}. Who is {c}?',
                           '{a} and {b} belong to {p} and {q} respectively. Who belongs to {c} and who belongs to {other}?'),
                 'dev': ('Of the two, {a} is classified as {p} and {b} as {q}. Identify the member of {c}.',)}


def quantity_lessons(split):
    dev = split == 'dev'
    rng = random.Random(28305 if dev else 28304)
    rows = []
    for family, templates in QUANTITY_LANGUAGE[split].items():
        for variant, pattern in enumerate(templates):
            for _ in range(18 if dev else 75):
                multiplier = rng.randint(8, 12) if dev else rng.randint(2, 7)
                duration = rng.randint(7, 11) if dev else rng.randint(2, 6)
                c, d = rng.randint(13, 19), rng.randint(3, 5)
                if family in ('distance', 'missing', 'event_distance'):
                    minutes = family == 'event_distance' or (family == 'distance' and variant < 2)
                    a, b = (multiplier * 60, duration) if minutes else (multiplier, duration)
                    values = (None if family == 'missing' and variant == 1 else a,
                              None if family == 'missing' and variant == 0 else b)
                    units = ('kmph', 'min' if minutes else 'h')
                    result = None if None in values else multiplier * duration
                    op, out = 'mul', 'km'
                elif family in ('speed', 'duration'):
                    a, b = multiplier * duration, duration
                    values, units = (a, b), ('km', 'h' if family == 'speed' else 'kmph')
                    result = multiplier
                    op, out = 'div', 'kmph' if family == 'speed' else 'h'
                elif family == 'two_legs':
                    a, b = multiplier, duration
                    values, units = (a, b), ('kmph', 'h')
                    result = a * b + c * d
                    op, out = 'mul', 'km'
                else:
                    a, b = multiplier, duration * 1000
                    values, units = (a, b), ('km', 'm')
                    result = multiplier + duration
                    op, out = 'add', 'km'
                plan = {'kind': 'quantity', 'steps': [{'value': value, 'unit': unit}
                                                      for value, unit in zip(values, units)] + [{'op': op}],
                        'unit': out}
                if family == 'two_legs':
                    plan['steps'].extend([{'value': c, 'unit': 'kmph'}, {'value': d, 'unit': 'h'},
                                          {'op': 'mul'}, {'op': 'add'}])
                text = pattern.format(a=a, b=b, c=c, d=d)
                if not dev:
                    variant_style = rng.randrange(3)
                    if variant_style == 1:
                        text = text.replace('metres', 'meters')
                    elif variant_style == 2:
                        for full, short in (('kilometres per hour', 'km/h'), ('kilometres', 'km'),
                                            ('metres', 'm'), ('minutes', 'min'), ('hours', 'h')):
                            text = text.replace(full, short)
                rows.append(old.row('@forward', text, contract.quantity_target(plan), 'quantity_' + family))
                if result is not None:
                    native = {'kind': 'quantity', 'status': 'ANSWER', 'answer': result, 'unit': out,
                              'quantity': contract.QUANTITY_NAMES[contract.UNITS[out][0]],
                              'basis': contract.quantity_basis(plan)}
                    rows.append(old.row('@reverse', contract.reverse_source(native),
                                        contract.reverse_quantity_target(native), 'quantity_reverse_' + out))
    return rows


def role_lessons(split):
    dev = split == 'dev'
    rng = random.Random(28307 if dev else 28306)
    rows = []
    labels = ('coordinator', 'assistant', 'surveyor', 'coach') if dev else (
        'driver', 'mechanic', 'biologist', 'teacher', 'sailor', 'librarian')
    for i in range(40 if dev else 200):
        make_name = lambda: ''.join(rng.choice('bcdfgklmnprstvz' if j % 2 == 0 else 'aeiou')
                                    for j in range(5)).capitalize()
        a, b = make_name(), make_name()
        if a == b:
            continue
        p, q = rng.sample(labels, 2)
        question = p if i % 2 else q
        for first, second in ((p, q), (q, p)):
            phrases = ROLE_LANGUAGE[split]
            wording = i % len(phrases)
            other = p if question == q else q
            phrase = phrases[wording].format(a=a, b=b, p=first, q=second, c=question, other=other)
            facts = [(a, first), (b, second)]
            if wording == 1:
                facts.reverse()
            queries = [question, other] if wording == 2 else [question]
            rows.append(old.row('@forward', phrase, old.class_plan(facts, queries), 'roles'))
            native = {'kind': 'class', 'status': 'ANSWER', 'answer': [[a if first == name else b, name]
                                                                  for name in queries]}
            rows.append(old.row('@reverse', old.result_tokens(native), old.reverse_target(native), 'roles_reverse'))
    return rows


def lessons(x, a, pairs, split):
    replay = old.make_curriculum(x, a, pairs, split)
    rows = replay + quantity_lessons(split) + role_lessons(split)
    unique = {}
    ambiguous = set()
    for row in rows:
        target = [token.casefold() if isinstance(token, str) and row['mode'] == '@reverse' else token
                  for token in row['target']]
        row = dict(row, target=target)
        source = tuple(row['source'])
        if source in unique and unique[source]['target'] != target:
            ambiguous.add(source)
        unique.setdefault(source, row)
    return [row for source, row in unique.items() if source not in ambiguous]
