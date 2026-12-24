"""Diverse, non-leaking bilingual curriculum for NEXUS-028R8.

Strictly separates train and dev by templates, vocabulary, entity names, roles,
and number ranges. Never touches runtime inference or exam files.
"""

from collections import defaultdict
from copy import deepcopy
from itertools import cycle
import math
import random
import time

import torch
from torch.nn import functional as F

import nexus028 as old
import nexus028r3_contract as contract
import nexus028r3_curriculum as r3_cur
import nexus028r8_model as r8_model


SEED = 28808


# ---------------------------------------------------------------------------
# Diverse Quantity Templates (disjoint between train and dev)
# ---------------------------------------------------------------------------

QTY_TEMPLATES = {
    'train': {
        'speed_h': (
            'A {veh} travels {a} km in {b} hours. What is its average speed in km/h?',
            'In {b} hours a {veh} covers {a} kilometres. Give its speed in kilometres per hour.',
            'The {veh} covered {a} kilometres during {b} hours. Find the average speed in km/h.',
            'Covering {a} km took the {veh} {b} hours. Calculate the speed in kilometres per hour.',
            'A route of {a} kilometres takes {b} hours. What average speed in km/h is that?',
            'If a {veh} goes {a} km over {b} hours, what speed in km/h does it maintain?',
            'The trip length is {a} km and lasts {b} hours. Compute the average speed in km/h.',
            'It takes {b} hours for the {veh} to move {a} kilometres. State the speed in km/h.',
        ),
        'speed_min': (
            'The station is {a} km away and must be reached in {b} minutes. What average speed in km/h is needed?',
            'A {veh} covers {a} kilometres in {b} minutes. Find the average speed in km/h.',
            'In {b} minutes the {veh} moves {a} km. What is its average speed in kilometres per hour?',
            'To cross {a} km in {b} minutes, what average speed in km/h is required?',
            'The {veh} has {b} minutes to travel {a} kilometres. Calculate the average speed in km/h.',
            'A distance of {a} km is completed in {b} minutes. Give the speed in km/h.',
            'Reaching a point {a} km away within {b} minutes requires what average speed in km/h?',
            'The target is {a} kilometres away and closes in {b} minutes. What speed in km/h gets there in time?',
        ),
        'distance_min': (
            'A {veh} moves at {a} kilometres per hour for {b} minutes. How many kilometres does it cover?',
            'For {b} minutes a {veh} keeps a steady {a} km/h. Find the distance in kilometres.',
            'How far in kilometres will a {veh} travel in {b} minutes at {a} km/h?',
            'Moving at {a} km/h, what distance in km does the {veh} cover after {b} minutes?',
            'How far from the marker will the {veh} be {b} minutes after passing it? It holds a steady {a} km/h. Give the distance in kilometres.',
            'A {veh} runs for {b} minutes while maintaining {a} kilometres per hour. State the distance in km.',
            'If the {veh} keeps {a} km/h for {b} minutes, how many kilometres does it travel?',
            'After {b} minutes at a constant {a} km/h, what distance in kilometres has the {veh} covered?',
        ),
        'distance_h': (
            'At {a} kilometres per hour, how far in kilometres can a {veh} travel in {b} hours?',
            'A {veh} keeps a steady {a} km/h for {b} hours. What distance in kilometres does it cover?',
            'For {b} hours the {veh} travels at {a} km/h. Find the distance in km.',
            'Over {b} hours at {a} kilometres per hour, how many kilometres does the {veh} go?',
            'If a {veh} maintains {a} km/h during {b} hours, give the distance in kilometres.',
            'The {veh} operates for {b} hours at {a} km/h. Calculate its distance in kilometres.',
        ),
        'duration_h': (
            'A {veh} covers {a} kilometres at {b} kilometres per hour. How many hours does the journey take?',
            'At {b} km/h, how many hours will it take the {veh} to travel {a} km?',
            'The destination is {a} km away. Holding {b} km/h, how many hours are needed?',
            'Moving at a steady {b} kilometres per hour over {a} kilometres takes how many hours?',
            'How many hours does a {veh} need to go {a} km at {b} km/h?',
            'A {veh} must cover {a} kilometres while holding {b} km/h. Find the duration in hours.',
        ),
        'duration_min': (
            'The next stop is {a} kilometres away. If the {veh} holds a constant {b} kilometres per hour, how many minutes will it take?',
            'A {veh} travels {a} km at {b} km/h. How many minutes does it take?',
            'At a steady {b} km/h, how many minutes are required to cover {a} kilometres?',
            'Covering {a} kilometres at {b} kilometres per hour takes how many minutes?',
            'How many minutes will the {veh} need to reach a point {a} km ahead at {b} km/h?',
            'If a {veh} keeps {b} km/h over {a} km, give the travel time in minutes.',
            'The point is {a} km down the track and the {veh} holds {b} km/h. How many minutes to arrive?',
        ),
        'addition_km_m': (
            'A {veh} travels {a} kilometres and then {b} metres. What is the total distance in kilometres?',
            'First the {veh} goes {a} km, then another {b} m. Find the combined distance in kilometres.',
            'One leg is {a} kilometres long and the next adds {b} metres. How many kilometres together?',
            'Combine a {a} km stretch with a {b} metre stretch. Give the total in kilometres.',
            'The route has {a} km followed by {b} metres. What is the total length in km?',
        ),
        'addition_m_km': (
            'The first segment is {a} metres long. The next one adds another {b} kilometres. How many kilometres do both segments cover together?',
            'A {veh} covers {a} metres and then {b} kilometres. What is the total distance in kilometres?',
            'Starting with {a} m, the path continues for {b} km. Give the total distance in km.',
            'First {a} metres are covered, followed by {b} kilometres. How many kilometres in total?',
            'The initial section measures {a} metres and the second adds {b} kilometres. Find the combined length in kilometres.',
            'Add a {a} m leg and a {b} km leg. State the total distance in kilometres.',
        ),
        'two_legs': (
            'A {veh} moves at {a} kilometres per hour for {b} hours, then at {c} kilometres per hour for {d} hours. What is the total distance in kilometres?',
            'A {veh} spends {b} hours moving at {a} kilometres per hour. It then spends the next {d} hours at {c} kilometres per hour. How many kilometres did it cover in all?',
            'First the {veh} runs for {b} hours at {a} km/h, then for {d} hours at {c} km/h. Give the total distance in kilometres.',
            'During {b} hours the {veh} holds {a} km/h; for the following {d} hours it holds {c} km/h. Find the combined distance in km.',
            'The {veh} travels at {a} km/h for {b} hours and next at {c} km/h for {d} hours. How many kilometres altogether?',
            'For {b} hours a {veh} goes {a} km/h, after which it goes {c} km/h for {d} hours. Compute total kilometres.',
        ),
        'event_distance': (
            'A {veh} passes a marker at {a} kilometres per hour. A signal sounds {b} minutes later. Another object is {c} kilometres away. How many kilometres from the marker is the {veh} when the signal sounds?',
            'Moving at {a} km/h, a {veh} crosses a gate. After {b} minutes a bell rings. A separate tower is {c} km away. How far in kilometres is the {veh} from the gate at the bell?',
            'A {veh} goes past a buoy at {a} km/h. A flare fires {b} minutes later. Meanwhile a ship sits {c} km offshore. Give the distance in kilometres the {veh} travelled from the buoy.',
        ),
        'missing_h': (
            'A {veh} moves at {a} kilometres per hour. How far will it go in kilometres? I have not supplied the number of hours yet.',
            'A {veh} travels at {a} km/h. Find the distance in kilometres. The time in hours is unknown.',
            'The {veh} keeps {a} km/h, and I need the distance in kilometres, but the hours have not been given.',
            'Moving at {a} kilometres per hour, how many kilometres does the {veh} cover? The duration in hours is missing.',
            'Given a speed of {a} km/h, calculate the distance in km; the number of hours is not yet provided.',
        ),
        'missing_speed': (
            'The trip lasts {b} hours. Its speed in kilometres per hour is unknown. Find the distance in kilometres.',
            'A {veh} runs for {b} hours, but the speed in km/h has not been supplied. How far in kilometres does it go?',
            'Duration is {b} hours and speed in kilometres per hour is missing. What is the distance in km?',
        ),
    },
    'dev': {
        'speed_h': (
            'Over an interval of {b} hours, the {veh} traverses {a} kilometres. Report the mean speed in km/h.',
            'The {veh} completes {a} km across {b} hours. State the resulting rate in kilometres per hour.',
        ),
        'speed_min': (
            'A {veh} must cross {a} kilometres within {b} minutes. Determine the mean speed in km/h.',
            'Within {b} minutes, {a} km are traversed by the {veh}. Report the speed in km/h.',
        ),
        'distance_min': (
            'Maintaining {a} km/h across {b} minutes, determine how many kilometres the {veh} advances.',
            'The {veh} sustains {a} kilometres per hour over {b} minutes. Report the displacement in km.',
        ),
        'distance_h': (
            'Sustaining {a} km/h across {b} hours, state the total displacement of the {veh} in kilometres.',
        ),
        'duration_h': (
            'Holding {b} km/h along a {a} kilometre span, determine the elapsed hours.',
        ),
        'duration_min': (
            'Along a {a} km span at a steady {b} km/h, determine how many minutes elapse.',
            'Holding {b} kilometres per hour over {a} kilometres, report the duration in minutes.',
        ),
        'addition_km_m': (
            'Two consecutive spans measure {a} kilometres and {b} metres. Report their sum in kilometres.',
        ),
        'addition_m_km': (
            'An initial span of {a} metres is followed by {b} kilometres. Report their combined length in kilometres.',
        ),
        'two_legs': (
            'The {veh} operates {b} hours at {a} km/h and subsequently {d} hours at {c} km/h. Report total kilometres.',
        ),
        'event_distance': (
            'Passing a beacon at {a} km/h, the {veh} continues until an alert triggers {b} minutes later. A cliff lies {c} km away. Report the displacement in kilometres from the beacon.',
        ),
        'missing_h': (
            'The {veh} cruises at {a} km/h. Report the displacement in kilometres, noting that the elapsed hours are omitted.',
        ),
        'missing_speed': (
            'The {veh} operates for {b} hours while its speed in km/h is omitted. Report the displacement in kilometres.',
        ),
    },
}

TRAIN_VEHICLES = ('truck', 'boat', 'cyclist', 'runner', 'ferry', 'drone', 'shuttle', 'train', 'cart', 'vessel', 'scooter', 'barge')
DEV_VEHICLES = ('glider', 'rover', 'craft', 'probe', 'sled', 'crawler')


# ---------------------------------------------------------------------------
# Diverse Role / Class Templates (disjoint between train and dev)
# ---------------------------------------------------------------------------

ROLE_TEMPLATES = {
    'train': (
        ('{a} is a {p} and {b} is a {q}. Which person is the {c}?', 1),
        ('{a} is the {p} and {b} is the {q}. Which person is the {c}?', 1),
        ('{a} holds the {p} job, while {b} works as a {q}. Which person is the {c}?', 1),
        ('{a} works as a {p}, whereas {b} holds the {q} role. Who is the {c}?', 1),
        ('At the site, {a} is the {p} and {b} is the {q}. Identify the {c}.', 1),
        ('{a} is assigned as {p}; {b} serves as {q}. Which one is the {c}?', 1),
        ('{a} is the {p} and {b} is the {q}. Which person is the {c}, and which one is the {other}?', 2),
        ('{a} holds the {p} job, while {b} works as a {q}. Which person is the {c}, and which one is the {other}?', 2),
        ('{a} works as the {p} while {b} is the {q}. Who is the {c} and who is the {other}?', 2),
        ('{a} and {b} serve as {p} and {q} respectively. Who is the {c} and who is the {other}?', 2),
        ('For the shift, {a} is a {p} and {b} is a {q}. Name the {c}.', 1),
        ('{b} is the {q}, while {a} is the {p}. Which person is the {c}?', 1),
    ),
    'dev': (
        ('Among the pair, {a} serves as {p} and {b} serves as {q}. Name the {c}.', 1),
        ('In this roster, {a} occupies the {p} post while {b} occupies the {q} post. Identify the {c} and the {other}.', 2),
        ('Meanwhile {b} is listed as {q}, and {a} is listed as {p}. Which member is the {c}?', 1),
    ),
}

# Morphological action-to-role pairs: disjoint between train and dev, and disjoint from exam!
MORPH_ROLES_TRAIN = (
    ('baker', 'bakes bread'),
    ('builder', 'builds frames'),
    ('teacher', 'teaches classes'),
    ('writer', 'writes notes'),
    ('driver', 'drives the coach'),
    ('singer', 'sings the chorus'),
    ('climber', 'climbs the wall'),
    ('cleaner', 'cleans the hall'),
    ('planner', 'plans the route'),
    ('tracker', 'tracks the signal'),
    ('printer', 'prints the sheet'),
    ('welder', 'welds the beam'),
    ('guard', 'guards the gate'),
    ('pilot', 'pilots the craft'),
    ('editor', 'edits the draft'),
    ('inspector', 'inspects the line'),
    ('operator', 'operates the crane'),
    ('director', 'directs the scene'),
)

MORPH_ROLES_DEV = (
    ('sculptor', 'sculpts the clay'),
    ('governor', 'governs the zone'),
    ('collector', 'collects the tickets'),
    ('observer', 'observes the sky'),
)

TRAIN_ROLE_WORDS = (
    'mechanic', 'biologist', 'sailor', 'librarian', 'nurse', 'chemist',
    'clerk', 'plumber', 'gardener', 'mason', 'tailor', 'carpenter',
    'barista', 'curator', 'analyst', 'auditor', 'chemist', 'botanist',
)
DEV_ROLE_WORDS = ('surveyor', 'coordinator', 'assistant', 'coach', 'dispatcher', 'technician')


def make_name(rng, split):
    if split == 'train':
        c1 = 'BDFGHJKLMNPRSTW'
        v = 'aeiou'
        c2 = 'lmnrstvz'
    else:
        c1 = 'CEKPQXY'
        v = 'aeiou'
        c2 = 'dfghkpw'
    return (rng.choice(c1) + rng.choice(v) + rng.choice(c2) + rng.choice(v) + rng.choice(c2)).capitalize()


def build_quantity_rows(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (101 if dev else 100))
    vehicles = DEV_VEHICLES if dev else TRAIN_VEHICLES
    rows = []

    for family, templates in QTY_TEMPLATES[split].items():
        per_tpl = 14 if dev else 45
        for tpl in templates:
            for _ in range(per_tpl):
                veh = rng.choice(vehicles)
                m = rng.randint(11, 18) if dev else rng.randint(2, 10)
                k = rng.randint(7, 13) if dev else rng.randint(2, 6)
                c = rng.randint(14, 23) if dev else rng.randint(3, 13)
                d = rng.randint(4, 7) if dev else rng.randint(2, 5)

                if family == 'speed_h':
                    a, b = m * k, k
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'h'}, {'op': 'div'}], 'unit': 'kmph'}
                    ans = m
                elif family == 'speed_min':
                    # a km in b minutes -> speed = a * 60 / b kmph (choose b dividing 60*a)
                    b = rng.choice((12, 15, 20, 30, 40, 45) if dev else (10, 12, 15, 20, 24, 30, 36, 45))
                    # pick ans such that a = ans * b / 60 is integer
                    step = 60 // math.gcd(60, b)
                    mult = rng.randint(4, 9) if dev else rng.randint(1, 5)
                    ans = step * mult * (2 if step == 1 else 1)
                    a = (ans * b) // 60
                    if a <= 0:
                        continue
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'min'}, {'op': 'div'}], 'unit': 'kmph'}
                elif family == 'distance_min':
                    b = rng.choice((10, 12, 15, 20, 30, 40) if dev else (5, 10, 12, 15, 20, 24, 30, 35, 40, 45))
                    step = 60 // math.gcd(60, b)
                    mult = rng.randint(4, 10) if dev else rng.randint(2, 8)
                    a = step * mult * (3 if step <= 3 else 1)
                    ans = (a * b) // 60
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'min'}, {'op': 'mul'}], 'unit': 'km'}
                elif family == 'distance_h':
                    a, b = m * 5, k
                    ans = a * b
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}
                elif family == 'duration_h':
                    b = m * 4
                    a = b * k
                    ans = k
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'h'}
                elif family == 'duration_min':
                    ans = rng.choice((15, 20, 30, 40, 45, 50) if dev else (10, 12, 15, 20, 25, 30, 36, 40, 45))
                    step = 60 // math.gcd(60, ans)
                    mult = rng.randint(4, 10) if dev else rng.randint(2, 8)
                    b = step * mult * (3 if step <= 3 else 1)
                    a = (b * ans) // 60
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'min'}
                elif family == 'addition_km_m':
                    a, b = m, k * 1000
                    ans = m + k
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'm'}, {'op': 'add'}], 'unit': 'km'}
                elif family == 'addition_m_km':
                    a, b = k * 1000, m
                    ans = m + k
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'm'}, {'value': b, 'unit': 'km'}, {'op': 'add'}], 'unit': 'km'}
                elif family == 'two_legs':
                    a, b = m * 3, k
                    ans = a * b + c * d
                    plan = {
                        'kind': 'quantity',
                        'steps': [
                            {'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'},
                            {'value': c, 'unit': 'kmph'}, {'value': d, 'unit': 'h'}, {'op': 'mul'},
                            {'op': 'add'},
                        ],
                        'unit': 'km',
                    }
                elif family == 'event_distance':
                    b = rng.choice((10, 15, 20, 30))
                    step = 60 // math.gcd(60, b)
                    a = step * rng.randint(3, 12)
                    ans = (a * b) // 60
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'min'}, {'op': 'mul'}], 'unit': 'km'}
                elif family == 'missing_h':
                    a, b = m * 4 + 3, 0
                    ans = None
                    plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': None, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}
                else:  # missing_speed
                    a, b = 0, k
                    ans = None
                    plan = {'kind': 'quantity', 'steps': [{'value': None, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}

                text = tpl.format(veh=veh, a=a, b=b, c=c, d=d)
                if not dev and rng.random() < 0.35:
                    text = text.replace('kilometres per hour', 'km/h').replace('kilometres', 'km').replace('metres', 'meters')
                rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r8_qty_' + family))
                if ans is not None:
                    out_unit = plan['unit']
                    native = {
                        'kind': 'quantity',
                        'status': 'ANSWER',
                        'answer': ans,
                        'unit': out_unit,
                        'quantity': contract.QUANTITY_NAMES[contract.UNITS[out_unit][0]],
                        'basis': contract.quantity_basis(plan),
                    }
                    rows.append(old.row('@reverse', contract.reverse_source(native),
                                        contract.reverse_quantity_target(native),
                                        'r8_rev_qty_' + out_unit, {'native': native}))
    return rows


def build_role_rows(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (201 if dev else 200))
    role_pool = DEV_ROLE_WORDS if dev else TRAIN_ROLE_WORDS
    morph_pool = MORPH_ROLES_DEV if dev else MORPH_ROLES_TRAIN
    rows = []

    # 1. Standard & counterfactual role assignment rows
    count = 36 if dev else 180
    for i in range(count):
        a, b = make_name(rng, split), make_name(rng, split)
        if a == b:
            continue
        p, q = rng.sample(role_pool, 2)
        tpl, nq = ROLE_TEMPLATES[split][i % len(ROLE_TEMPLATES[split])]
        # Counterfactual pairs: exact same question with swapped role assignments!
        ask_primary = p if i % 2 == 0 else q
        ask_other = q if ask_primary == p else p
        for first, second in ((p, q), (q, p)):
            text = tpl.format(a=a, b=b, p=first, q=second, c=ask_primary, other=ask_other)
            # Determine fact order matching surface order
            if tpl.startswith('{b}') or tpl.startswith('Meanwhile {b}'):
                facts = [(b, second), (a, first)]
            else:
                facts = [(a, first), (b, second)]
            queries = [ask_primary, ask_other] if nq == 2 else [ask_primary]
            rows.append(old.row('@forward', text, old.class_plan(facts, queries), 'r8_roles'))
            answer = [[a if first == role else b, role] for role in queries]
            native = {'kind': 'class', 'status': 'ANSWER', 'answer': answer}
            rows.append(old.row('@reverse', contract.reverse_source(native),
                                old.reverse_target(native), 'r8_rev_roles', {'native': native}))

    # 2. Morphological verb-to-role cue rows (teaches char n-gram alignment without hardcoding!)
    morph_count = 24 if dev else 140
    for i in range(morph_count):
        a, b = make_name(rng, split), make_name(rng, split)
        if a == b:
            continue
        (r1, act1), (r2, act2) = rng.sample(morph_pool, 2)
        for (first, f_act), (second, s_act) in (((r1, act1), (r2, act2)), ((r2, act2), (r1, act1))):
            target_role, target_act = (first, f_act) if i % 2 == 0 else (second, s_act)
            if dev:
                text = f'During this session, {a} is the {first} and {b} is the {second}. Who {target_act}?'
            else:
                lead = ('For the session,', 'In the workshop,', 'On the team,', 'Today,')[i % 4]
                text = f'{lead} {a} is the {first} and {b} is the {second}. Who {target_act}?'
            facts = [(a, first), (b, second)]
            rows.append(old.row('@forward', text, old.class_plan(facts, [target_role]), 'r8_roles_morph'))
    return rows


def build_abstention_rows(split):
    stems = (
        ('Good evening', 'Carry on please', 'There is more context', 'Wait a moment', 'Not sure yet')
        if split == 'dev' else
        ('Good morning', 'Hello there', 'Thanks for the help', 'All right', 'Please continue',
         'Can you repeat that', 'Hold on', 'Let us change the topic', 'I will check later', 'Sounds reasonable')
    )
    return [old.row('@forward', s + end, ['@reject', '@end'], 'r8_reject')
            for s in stems for end in ('', '.', '!', '?')]


def build_datasets(x, a, parent_dir):
    """Build train/dev datasets combining historical replay with diverse R8 lessons."""
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)

    splits = {}
    for split in ('train', 'dev'):
        historic = r3_cur.lessons(x, a, pairs, split)
        novel = build_quantity_rows(split) + build_role_rows(split) + build_abstention_rows(split)
        unique = {}
        ambiguous = set()
        for row in historic + novel:
            if len(row['source']) > r8_model.LIMIT or len(row['target']) + 1 > r8_model.LIMIT:
                continue
            target = [tok.casefold() if isinstance(tok, str) and row['mode'] == '@reverse' else tok
                      for tok in row['target']]
            row = dict(row, target=target)
            key = tuple(row['source'])
            if key in unique and unique[key]['target'] != target:
                ambiguous.add(key)
            unique.setdefault(key, row)
        splits[split] = [row for key, row in unique.items() if key not in ambiguous]

    train = splits['train']
    train_sources = {tuple(r['source']) for r in train}
    dev = [r for r in splits['dev'] if tuple(r['source']) not in train_sources]

    ops = sorted({proc for _, proc in pairs})
    vocab = old.Vocab(train, ops)
    # Ensure all contract unit/op markers are in vocab
    extra_markers = (
        ['@quantity', '@lit', '@missing', '@out', '@reject', '@end']
        + [contract.unit_token(u) for u in contract.UNITS]
        + ['@calc:' + op for op in contract.OPERATIONS]
        + ['@basis:stated_rates', '@basis:provided_quantities']
    )
    missing = [m for m in extra_markers if m not in vocab.stoi]
    if missing:
        vocab.itos = vocab.itos + missing
        vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
        vocab.n = len(vocab.itos)

    return vocab, train, dev


def eval_dev(model, vocab, rows, features, device):
    """Evaluate dev macro accuracy, separating forward and reverse macro."""
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r8_model.greedy_batch(model, vocab, rows, features, device)
    for row, pred in zip(rows, preds):
        native = row.get('meta', {}).get('native')
        if row['mode'] == '@reverse' and native is not None:
            ok = contract.checked_english(pred, native) is not None
        else:
            ok = old.seq_correct(pred, row)
        g = groups[row['group']]
        g['correct'] += int(ok)
        g['total'] += 1
    fwd_scores = [v['correct'] / v['total'] for k, v in groups.items() if not ('reverse' in k or '_rev_' in k)]
    rev_scores = [v['correct'] / v['total'] for k, v in groups.items() if ('reverse' in k or '_rev_' in k)]
    fwd_macro = sum(fwd_scores) / max(1, len(fwd_scores))
    rev_macro = sum(rev_scores) / max(1, len(rev_scores))
    # Balanced selection criterion: equal weight on forward and reverse mastery
    combined = 0.5 * (fwd_macro + rev_macro)
    return combined, fwd_macro, rev_macro, dict(groups)


def train_model(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Train TransducerR8 from scratch with balanced sampling and dev-only checkpoint selection."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r8_model.TransducerR8(vocab.n, dim=args.dim, nhead=6, num_layers=3, ff_dim=512).to(device)
    param_count = sum(p.numel() for p in model.parameters())

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)

    # Separate forward and reverse pools so neither dominates
    fwd_groups = sorted(k for k in by_group if not ('reverse' in k or '_rev_' in k))
    rev_groups = sorted(k for k in by_group if ('reverse' in k or '_rev_' in k))
    old.b.require(fwd_groups and rev_groups, 'Both forward and reverse training groups are required.')

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 8)
    train_ac, train_cov = old.academy_features(semantic, train_rows, device)
    dev_ac, dev_cov = old.academy_features(semantic, dev_sample, device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-2)
    warmup = min(200, max(20, args.updates // 12))

    def lr_lambda(step):
        if step < warmup:
            return float(step + 1) / float(warmup)
        progress = (step - warmup) / max(1, args.updates - warmup)
        return 0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * progress))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

    started = time.monotonic()
    deadline = started + args.train_seconds
    log = report['training'] = {
        'seed': SEED,
        'parameters': param_count,
        'selection': 'dev_only balanced 0.5*(forward_macro + reverse_macro)',
        'updates': 0,
        'train_rows': len(train_rows),
        'dev_rows': len(dev_rows),
        'dev_sample_rows': len(dev_sample),
        'academy_train_rows': train_cov,
        'academy_dev_rows': dev_cov,
        'vocab_size': vocab.n,
        'dev': [],
    }

    fwd_cycle = cycle(fwd_groups)
    rev_cycle = cycle(rev_groups)
    best_state = None
    best_score = -1.0
    eval_every = max(100, args.eval_every)

    for step in range(1, args.updates + 1):
        if time.monotonic() >= deadline:
            break
        model.train()
        # 75% forward groups, 25% reverse groups (forward is much harder & more diverse)
        indices = []
        for slot in range(args.batch):
            grp = next(rev_cycle if slot % 4 == 0 else fwd_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, ng_ids, ng_off, ac, dec_in, target = r8_model.pack_batch(vocab, chosen, train_ac[indices], device)
        logits = model(s, sh, ng_ids, ng_off, ac, dec_in)
        loss = F.cross_entropy(logits.flatten(0, 1), target.flatten(), ignore_index=0)
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R8 training.')

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        log['updates'] = step

        if step == 1 or step % eval_every == 0 or step == args.updates:
            score, fwd_m, rev_m, counts = eval_dev(model, vocab, dev_sample, dev_ac, device)
            log['dev'].append({
                'step': step,
                'loss': round(float(loss.item()), 5),
                'combined': round(score, 4),
                'forward_macro': round(fwd_m, 4),
                'reverse_macro': round(rev_m, 4),
                'groups': counts,
            })
            print(f'R8 step {step}/{args.updates} | loss={loss.item():.4f} | dev fwd={fwd_m:.1%} rev={rev_m:.1%} combined={score:.1%}',
                  flush=True)
            if score > best_score:
                best_score = score
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                log['selected_step'] = step
                log['best_combined'] = round(score, 4)
                log['best_forward_macro'] = round(fwd_m, 4)
                log['best_reverse_macro'] = round(rev_m, 4)

    old.b.require(best_state is not None, 'No R8 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=True)
    return model.eval().requires_grad_(False)
