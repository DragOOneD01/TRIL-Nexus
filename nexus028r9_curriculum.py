"""Combinatorial, clause-shuffled bilingual curriculum and training for NEXUS-028R9.

Randomizes operand order, clause order, unit spellings, and filler nouns so the
transducer learns genuine local unit-number and question-role binding rather than
memorizing fixed sentence templates.
"""

from collections import defaultdict
from itertools import cycle
import math
import random
import time

import torch

import nexus028 as old
import nexus028r3_contract as contract
import nexus028r3_curriculum as r3_cur
import nexus028r8_curriculum as r8_cur
import nexus028r9_model as r9_model


SEED = 28909

UNIT_SURFACE = {
    'km': ('km', 'kilometres', 'kilometers'),
    'm': ('m', 'metres', 'meters'),
    'h': ('h', 'hours'),
    'min': ('min', 'minutes'),
    'kmph': ('km/h', 'kilometres per hour', 'kilometers per hour'),
}

TRAIN_SUBJECTS = (
    'truck', 'boat', 'cyclist', 'runner', 'ferry', 'drone', 'shuttle',
    'train', 'cart', 'vessel', 'scooter', 'barge', 'tractor', 'bus',
)
DEV_SUBJECTS = ('glider', 'rover', 'craft', 'probe', 'sled', 'crawler')


def pick_unit(rng, unit, dev=False):
    opts = UNIT_SURFACE[unit]
    if dev:
        return rng.choice(opts[:2])
    return rng.choice(opts)


def build_combinatorial_quantity_rows(split):
    """Generate quantity problems with randomized clause order and unit surface forms."""
    dev = split == 'dev'
    rng = random.Random(SEED + (301 if dev else 300))
    subjects = DEV_SUBJECTS if dev else TRAIN_SUBJECTS
    rows = []

    families = (
        'speed_h', 'speed_min', 'distance_h', 'distance_min',
        'duration_h', 'duration_min', 'add_km_m', 'add_m_km',
        'two_legs', 'event_dist', 'missing_h', 'missing_speed',
    )

    per_family = 24 if dev else 260
    for fam in families:
        for i in range(per_family):
            veh = rng.choice(subjects)
            m = rng.randint(11, 19) if dev else rng.randint(2, 10)
            k = rng.randint(6, 12) if dev else rng.randint(2, 6)
            c = rng.randint(14, 24) if dev else rng.randint(3, 13)
            d = rng.randint(4, 7) if dev else rng.randint(2, 5)
            flip = rng.random() < 0.5

            if fam == 'speed_h':
                a, b, ans = m * k, k, m
                ukm, uh, uout = pick_unit(rng, 'km', dev), pick_unit(rng, 'h', dev), pick_unit(rng, 'kmph', dev)
                clauses = (
                    (f'The {veh} covers {a} {ukm} in {b} {uh}.', f'Over {b} {uh}, the {veh} travels {a} {ukm}.')[flip],
                    rng.choice((
                        f'What is the average speed in {uout}?',
                        f'Give the speed in {uout}.',
                        f'Find the average speed in {uout}.',
                        f'Calculate the rate in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'h'}, {'op': 'div'}], 'unit': 'kmph'}

            elif fam == 'speed_min':
                b = rng.choice((12, 15, 20, 30, 40, 45) if dev else (10, 12, 15, 18, 20, 24, 30, 36, 40, 45))
                step = 60 // math.gcd(60, b)
                mult = rng.randint(4, 9) if dev else rng.randint(1, 6)
                ans = step * mult * (2 if step == 1 else 1)
                a = (ans * b) // 60
                if a <= 0:
                    continue
                ukm, umin, uout = pick_unit(rng, 'km', dev), pick_unit(rng, 'min', dev), pick_unit(rng, 'kmph', dev)
                clauses = (
                    (f'The point is {a} {ukm} away and must be reached in {b} {umin}.',
                     f'In {b} {umin}, the {veh} has to cross {a} {ukm}.')[flip],
                    rng.choice((
                        f'What average speed in {uout} is required?',
                        f'What speed in {uout} will get the {veh} there in time?',
                        f'Find the average speed in {uout}.',
                        f'State the mean speed in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'min'}, {'op': 'div'}], 'unit': 'kmph'}

            elif fam == 'distance_h':
                a, b = m * 5, k
                ans = a * b
                usp, uh, uout = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'h', dev), pick_unit(rng, 'km', dev)
                clauses = (
                    (f'A {veh} holds {a} {usp} for {b} {uh}.',
                     f'For {b} {uh}, a {veh} keeps a steady {a} {usp}.')[flip],
                    rng.choice((
                        f'How far in {uout} does it travel?',
                        f'How many {uout} does it cover?',
                        f'Find the distance in {uout}.',
                        f'Give the distance in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}

            elif fam == 'distance_min':
                b = rng.choice((10, 12, 15, 20, 30, 40) if dev else (5, 10, 12, 15, 20, 24, 25, 30, 35, 40, 45))
                step = 60 // math.gcd(60, b)
                mult = rng.randint(4, 10) if dev else rng.randint(2, 8)
                a = step * mult * (3 if step <= 3 else 1)
                ans = (a * b) // 60
                usp, umin, uout = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'min', dev), pick_unit(rng, 'km', dev)
                if flip:
                    text = f'How far will the {veh} be {b} {umin} after passing the post? It keeps a steady {a} {usp}. Give the distance in {uout}.'
                else:
                    text = f'The {veh} maintains {a} {usp} for {b} {umin}. ' + rng.choice((
                        f'How many {uout} does it cover?',
                        f'Give the distance in {uout}.',
                        f'Find the distance in {uout}.',
                    ))
                clauses = (text,)
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'min'}, {'op': 'mul'}], 'unit': 'km'}

            elif fam == 'duration_h':
                b = m * 4
                a, ans = b * k, k
                ukm, usp, uout = pick_unit(rng, 'km', dev), pick_unit(rng, 'kmph', dev), pick_unit(rng, 'h', dev)
                clauses = (
                    (f'The destination is {a} {ukm} away and the {veh} holds {b} {usp}.',
                     f'Holding {b} {usp}, the {veh} must cover {a} {ukm}.')[flip],
                    rng.choice((
                        f'How many {uout} will the trip take?',
                        f'Find the travel time in {uout}.',
                        f'Give the duration in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'h'}

            elif fam == 'duration_min':
                ans = rng.choice((15, 20, 30, 40, 45, 50) if dev else (10, 12, 15, 20, 25, 30, 36, 40, 45))
                step = 60 // math.gcd(60, ans)
                mult = rng.randint(4, 10) if dev else rng.randint(2, 8)
                b = step * mult * (3 if step <= 3 else 1)
                a = (b * ans) // 60
                ukm, usp, uout = pick_unit(rng, 'km', dev), pick_unit(rng, 'kmph', dev), pick_unit(rng, 'min', dev)
                clauses = (
                    (f'The next stop is {a} {ukm} ahead. If the {veh} holds a constant {b} {usp},',
                     f'At a steady {b} {usp} over {a} {ukm},')[flip],
                    rng.choice((
                        f'how many {uout} will it take?',
                        f'give the travel time in {uout}.',
                        f'how many {uout} are needed to arrive?',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'min'}

            elif fam == 'add_km_m':
                a, b, ans = m, k * 1000, m + k
                ukm, um, uout = pick_unit(rng, 'km', dev), pick_unit(rng, 'm', dev), pick_unit(rng, 'km', dev)
                clauses = (
                    f'The first section is {a} {ukm} long and the second adds {b} {um}.',
                    rng.choice((
                        f'How many {uout} do both sections cover together?',
                        f'What is the total distance in {uout}?',
                        f'Give the combined length in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'm'}, {'op': 'add'}], 'unit': 'km'}

            elif fam == 'add_m_km':
                a, b, ans = k * 1000, m, m + k
                um, ukm, uout = pick_unit(rng, 'm', dev), pick_unit(rng, 'km', dev), pick_unit(rng, 'km', dev)
                clauses = (
                    f'The first segment is {a} {um} long. The next one adds another {b} {ukm}.',
                    rng.choice((
                        f'How many {uout} do both segments cover together?',
                        f'What is the total length in {uout}?',
                        f'Find the combined distance in {uout}.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'm'}, {'value': b, 'unit': 'km'}, {'op': 'add'}], 'unit': 'km'}

            elif fam == 'two_legs':
                a, b = m * 3, k
                ans = a * b + c * d
                usp1, uh1 = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'h', dev)
                usp2, uh2 = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'h', dev)
                uout = pick_unit(rng, 'km', dev)
                if flip:
                    leg1 = f'A {veh} spends {b} {uh1} moving at {a} {usp1}.'
                    leg2 = f'It then spends the next {d} {uh2} at {c} {usp2}.'
                else:
                    leg1 = f'A {veh} moves at {a} {usp1} for {b} {uh1}.'
                    leg2 = f'Next it runs at {c} {usp2} for {d} {uh2}.'
                q = rng.choice((
                    f'How many {uout} did it cover in all?',
                    f'What is the total distance in {uout}?',
                    f'Give the combined distance in {uout}.',
                ))
                clauses = (leg1, leg2, q)
                plan = {
                    'kind': 'quantity',
                    'steps': [
                        {'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'},
                        {'value': c, 'unit': 'kmph'}, {'value': d, 'unit': 'h'}, {'op': 'mul'},
                        {'op': 'add'},
                    ],
                    'unit': 'km',
                }

            elif fam == 'event_dist':
                b = rng.choice((10, 15, 20, 25, 30))
                step = 60 // math.gcd(60, b)
                a = step * rng.randint(3, 12)
                ans = (a * b) // 60
                usp, umin, ukm = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'min', dev), pick_unit(rng, 'km', dev)
                clauses = (
                    f'A {veh} passes a beacon at {a} {usp}. A horn sounds {b} {umin} later. Another object sits {c} {ukm} away.',
                    f'How many {ukm} from the beacon is the {veh} when the horn sounds?',
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'min'}, {'op': 'mul'}], 'unit': 'km'}

            elif fam == 'missing_h':
                a, ans = m * 4 + 3, None
                usp, ukm = pick_unit(rng, 'kmph', dev), pick_unit(rng, 'km', dev)
                clauses = (
                    f'A {veh} moves at {a} {usp}.',
                    rng.choice((
                        f'How far will it go in {ukm}? I have not supplied the number of hours yet.',
                        f'Find the distance in {ukm}. The duration in hours is unknown.',
                        f'Give the distance in {ukm}, noting that the hours are not provided yet.',
                    )),
                )
                plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'kmph'}, {'value': None, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}

            else:  # missing_speed
                b, ans = k, None
                uh, ukm, usp = pick_unit(rng, 'h', dev), pick_unit(rng, 'km', dev), pick_unit(rng, 'kmph', dev)
                clauses = (
                    f'The journey lasts {b} {uh}, while the speed in {usp} is not supplied yet.',
                    f'Find the distance in {ukm}.',
                )
                plan = {'kind': 'quantity', 'steps': [{'value': None, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'}], 'unit': 'km'}

            text = ' '.join(clauses)
            rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r9_qty_' + fam))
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
                                    'r9_rev_qty_' + out_unit, {'native': native}))
    return rows


def build_datasets(x, a, parent_dir):
    """Build train/dev datasets combining historical replay with combinatorial R9 lessons."""
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)

    splits = {}
    for split in ('train', 'dev'):
        historic = r3_cur.lessons(x, a, pairs, split)
        novel = (
            build_combinatorial_quantity_rows(split)
            + r8_cur.build_role_rows(split)
            + r8_cur.build_abstention_rows(split)
        )
        unique = {}
        ambiguous = set()
        for row in historic + novel:
            if len(row['source']) > r9_model.LIMIT or len(row['target']) + 1 > r9_model.LIMIT:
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
    preds = r9_model.greedy_batch_r9(model, vocab, rows, features, device)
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
    combined = 0.5 * (fwd_macro + rev_macro)
    return combined, fwd_macro, rev_macro, dict(groups)


def train_model(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Train TransducerR9 with pointer marginalization, filler word-dropout, and dev-only selection."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r9_model.TransducerR9(
        vocab.n, dim=args.dim, nhead=4, num_layers=2, ff_dim=args.dim * 3, dropout=args.dropout
    ).to(device)
    param_count = sum(p.numel() for p in model.parameters())

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)

    fwd_groups = sorted(k for k in by_group if not ('reverse' in k or '_rev_' in k))
    rev_groups = sorted(k for k in by_group if ('reverse' in k or '_rev_' in k))
    old.b.require(fwd_groups and rev_groups, 'Both forward and reverse training groups are required.')

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 8)
    train_ac, train_cov = old.academy_features(semantic, train_rows, device)
    dev_ac, dev_cov = old.academy_features(semantic, dev_sample, device)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=2e-2)
    warmup = min(250, max(20, args.updates // 12))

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
        'word_dropout': args.word_dropout,
        'dropout': args.dropout,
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
        indices = []
        for slot in range(args.batch):
            grp = next(rev_cycle if slot % 4 == 0 else fwd_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, ng_ids, ng_off, ac, dec_in, gold_v, is_cp, cp_mask = r9_model.pack_batch_r9(
            vocab, chosen, train_ac[indices], device, word_dropout=args.word_dropout, rng=rng
        )
        logits = model(s, sh, ng_ids, ng_off, ac, dec_in)
        loss = r9_model.pointer_marginal_loss(logits, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.05)
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R9 training.')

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
            print(f'R9 step {step}/{args.updates} | loss={loss.item():.4f} | dev fwd={fwd_m:.1%} rev={rev_m:.1%} combined={score:.1%}',
                  flush=True)
            if score > best_score:
                best_score = score
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                log['selected_step'] = step
                log['best_combined'] = round(score, 4)
                log['best_forward_macro'] = round(fwd_m, 4)
                log['best_reverse_macro'] = round(rev_m, 4)

    old.b.require(best_state is not None, 'No R9 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=True)
    return model.eval().requires_grad_(False)
