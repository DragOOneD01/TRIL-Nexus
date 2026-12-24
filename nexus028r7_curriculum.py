"""Authored bilingual-contract lessons for R7, separate from runtime scoring."""

from collections import defaultdict
from copy import deepcopy
from itertools import cycle
import random
import time

import torch
from torch.nn import functional as F

import nexus028 as old
import nexus028r3_contract as contract
import nexus028r3_training as replay
import nexus028r7_language as language


SEED = 28707
AUTHORED = ('quantity_focus_', 'roles_focus', 'unresolved_focus')


def amount_native(plan, answer):
    unit = plan['unit']
    return {'kind': 'quantity', 'status': 'ANSWER', 'answer': answer, 'unit': unit,
            'basis': contract.quantity_basis(plan), 'quantity': contract.QUANTITY_NAMES[contract.UNITS[unit][0]]}


def phrasing(native, style):
    unit = contract.UNITS[native['unit']][3].split()
    subject = native['quantity'].split()
    value = old.cp(native['answer'])
    qualifier = contract.RATE_QUALIFIER if native['basis'] == 'stated_rates' else ()
    if style == 0:
        return ['the', *subject, 'is', value, *unit, *qualifier, '.']
    if style == 1:
        return ['the', 'calculated', *subject, 'is', value, *unit, *qualifier, '.']
    return ['i', 'get', value, *unit, 'for', 'the', *subject, *qualifier, '.']


def focus_quantities(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (1 if dev else 2))
    rows = []
    for i in range(60 if dev else 180):
        # Same observations, different requests. Observed and nominal speeds
        # differ deliberately so the choice of evidence matters.
        elapsed = rng.randint(8, 15) if dev else rng.randint(2, 7)
        measured_rate = rng.randint(8, 14) if dev else rng.randint(2, 7)
        nominal_base = measured_rate + rng.randint(1, 4)
        # Choose a measured length that also gives an integral duration at
        # the nominal rate. All reference arithmetic lives in the curriculum.
        distance = elapsed * measured_rate * nominal_base
        minutes = i % 2 == 0
        duration_unit = 'min' if minutes else 'h'
        nominal = nominal_base * 60 if minutes else nominal_base
        average = measured_rate * nominal_base * (60 if minutes else 1)
        if dev:
            story = (f'The log records {distance} kilometres covered during {elapsed} {contract.UNITS[duration_unit][3]}. '
                     f'The equipment specification recommends {nominal} km/h.')
            asks = ('State the observed average in km/h from the log.',
                    'At the recommended rate over the recorded interval, give the predicted distance in km.',
                    f'At the recommended rate, how much time in {contract.UNITS[duration_unit][3]} would cover the logged distance?')
        else:
            vehicle = ('survey drone', 'delivery barge', 'maintenance truck')[i % 3]
            story = (f'The {vehicle} actually covers {distance} km in {elapsed} {contract.UNITS[duration_unit][3]}. '
                     f'Its rated speed is {nominal} kilometres per hour.')
            asks = ('What was the actual average speed, in kilometres per hour?',
                    'If it held the rated speed for the same elapsed time, how far would it get in kilometres?',
                    f'How many {contract.UNITS[duration_unit][3]} would it take to cover the actual distance at the rated speed?')
        tasks = ((distance, 'km', elapsed, duration_unit, 'div', 'kmph', average, 'speed'),
                 (nominal, 'kmph', elapsed, duration_unit, 'mul', 'km', nominal_base * elapsed, 'distance'),
                 (distance, 'km', nominal, 'kmph', 'div', duration_unit, elapsed * measured_rate, 'duration'))
        for ask, (x, xu, y, yu, op, unit, value, family) in zip(asks, tasks):
            plan = {'kind': 'quantity', 'steps': [{'value': x, 'unit': xu}, {'value': y, 'unit': yu}, {'op': op}], 'unit': unit}
            native = amount_native(plan, value)
            rows.append(old.row('@forward', story + ' ' + ask, contract.quantity_target(plan),
                                'quantity_focus_' + family, {'plan': plan}))
            rows.append(old.row('@reverse', contract.reverse_source(native), phrasing(native, i % 3),
                                'quantity_focus_reverse_' + unit, {'native': native}))
    return rows


def focus_roles(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (3 if dev else 4))
    roles = ('inspector', 'musician', 'gardener', 'guide') if dev else (
        'baker', 'welder', 'nurse', 'producer', 'plumber', 'chemist', 'clerk')
    rows = []
    for i in range(35 if dev else 110):
        names = [f'{stem}{rng.randrange(10, 99)}' for stem in ('Val' if dev else 'Jan', 'Eno' if dev else 'Luz')]
        # Original tokenization separates digits from words. Use the complete
        # alphabetic suffix as part of the name in both prompt and target.
        names = [name[:3] + chr(97 + int(name[-2]) % 10) + chr(97 + int(name[-1])) for name in names]
        first, second = rng.sample(roles, 2)
        for facts in (list(zip(names, (first, second))), list(zip(names, (second, first)))):
            (a, r_a), (b, r_b) = facts
            sample = (f'{b} is the {r_b}; meanwhile, {a} is the {r_a}.' if dev else
                      f'{a} is a {r_a} and {b} is a {r_b}.')
            for name in (first, second):
                ask = f'Which of the two is the {name}?' if dev else f'Identify the person who is the {name}.'
                bound = next(who for who, role in facts if role == name)
                rows.append(old.row('@forward', f'{sample} {ask}', old.class_plan(facts, [name]), 'roles_focus'))
                native = {'kind': 'class', 'status': 'ANSWER', 'answer': [[bound, name]]}
                rows.append(old.row('@reverse', contract.reverse_source(native), old.reverse_target(native),
                                    'roles_focus_reverse', {'native': native}))
    return rows


def focus_unresolved(split):
    fragments = (('Good evening', 'Please carry on', 'There is more to that', 'I meant the other case') if split == 'dev'
                 else ('Good morning', 'Thanks for your time', 'All right', 'Please continue', 'Can you repeat that',
                       'Hold on', 'This sounds familiar', 'There is a problem', 'I want to change the subject'))
    return [old.row('@forward', stem + ending, ['@reject', '@end'], 'unresolved_focus')
            for stem in fragments for ending in ('', '.', '!', '?')]


def rows(x, a, vocab, folder):
    _, historic_train, historic_dev = replay.build_training_data(x, a, vocab, folder)
    sets = []
    for split, historical in (('train', historic_train), ('dev', historic_dev)):
        unique = {}
        for row in [*historical, *focus_quantities(split), *focus_roles(split), *focus_unresolved(split)]:
            if row['mode'] == '@forward':
                source, _ = language.enrich(row['source'])
            else:
                source = row['source']
            row = {**row, 'original_source': row['source'], 'source': source}
            key = tuple(source), tuple(old.literal(row['target']))
            unique.setdefault(key, row)
        sets.append(list(unique.values()))
    train, dev = sets
    seen = {tuple(row['source']) for row in train}
    dev = [row for row in dev if tuple(row['source']) not in seen]
    discovered = old.Vocab(train, [])
    expanded = deepcopy(vocab)
    expanded.itos = vocab.itos + sorted(set(discovered.itos) - set(vocab.itos))
    expanded.stoi = {token: i for i, token in enumerate(expanded.itos)}
    expanded.n = len(expanded.itos)
    return expanded, train, dev


def score_dev(model, vocab, rows, features, device):
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    predictions = old.generate(model, vocab, rows, features, device, maxlen=80)
    for row, output in zip(rows, predictions):
        native = row['meta'].get('native')
        correct = (language.checked_english(output, native) is not None if native else old.seq_correct(output, row))
        group = groups[row['group']]
        group['correct'] += correct
        group['total'] += 1
    score = sum(result['correct'] / result['total'] for result in groups.values()) / len(groups)
    return score, dict(groups)


def optimize(a, baseline, vocab, semantic, training, dev, report):
    torch.manual_seed(SEED)
    rng = random.Random(SEED)
    model = replay.initialize(vocab, baseline)
    device = next(model.parameters()).device
    by_group = defaultdict(list)
    for i, row in enumerate(training):
        by_group[row['group']].append(i)
    focus = sorted(key for key in by_group if key.startswith(AUTHORED))
    historical = sorted(set(by_group) - set(focus))
    check_rows = old.sample_balanced(rng.sample(dev, len(dev)), 6)
    old.b.require(focus and historical and set(focus) <= {r['group'] for r in check_rows},
                  'A restored or new curriculum group is empty.')
    started = time.monotonic()
    deadline = started + a.train_seconds
    train_ac, train_coverage = old.academy_features(semantic, [dict(r, source=r['original_source']) for r in training], device)
    dev_ac, dev_coverage = old.academy_features(semantic, [dict(r, source=r['original_source']) for r in check_rows], device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    legacy_groups, focus_groups = cycle(historical), cycle(focus)
    log = report['training'] = {'seed': SEED, 'selection': 'balanced autoregressive dev macro with native-record reverse validation',
                                'updates': 0, 'train_rows': len(training), 'dev_rows': len(dev),
                                'academy_train_rows': train_coverage, 'academy_dev_rows': dev_coverage, 'dev': []}
    best, high = None, -1.0
    for step in range(1, a.updates + 1):
        if time.monotonic() >= deadline:
            break
        model.train()
        indices = [rng.choice(by_group[next(legacy_groups if slot % 3 == 0 else focus_groups)])
                   for slot in range(a.batch)]
        selected = [training[i] for i in indices]
        s, h, ac, decoder, target = old.batch(vocab, selected, train_ac[indices], device)
        output = model(s, h, ac, decoder)
        loss = F.cross_entropy(output.flatten(0, 1), target.flatten(), ignore_index=0)
        old.b.require(torch.isfinite(loss).item(), 'Non-finite translator loss.')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1)
        optimizer.step()
        log['updates'] = step
        if step == 1 or step % 100 == 0 or step == a.updates:
            score, counts = score_dev(model, vocab, check_rows, dev_ac, device)
            log['dev'].append({'step': step, 'macro': score, 'loss': loss.item(), 'groups': counts})
            print(f'Translator step {step}/{a.updates}. Dev macro {score:.1%}.', flush=True)
            if score > high:
                high = score
                best = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
                log['selected_step'] = step
    old.b.require(best is not None, 'No candidate completed development selection.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < a.updates
    model.load_state_dict(best, strict=True)
    return model.eval().requires_grad_(False)
