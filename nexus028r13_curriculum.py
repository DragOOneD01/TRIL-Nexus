"""NEXUS-028R13 curriculum & training: spaCy-enriched + @attr + @calc:sub + shared missing distance.

Strictly disjoint train/dev/exam splits with zero prompt leakage.
"""

from collections import defaultdict
from itertools import cycle
import math
import random
import time

import torch

import nexus028 as old
import nexus028r9_curriculum as r9_cur
import nexus028r9_model as r9_model
import nexus028r11_curriculum as r11_cur
import nexus028r13_contract as contract
import nexus028r13_model as r13_model


SEED = 28133

TRAIN_ENTITIES = (
    'pears', 'plums', 'grapes', 'cherries', 'olives', 'peppers', 'carrots', 'tomatoes',
    'quartz', 'marble', 'copper', 'bronze', 'steel', 'cedar', 'oak', 'maple',
)
DEV_ENTITIES = ('figs', 'peaches', 'melons', 'basalt', 'slate', 'silver', 'birch', 'pine')

TRAIN_PROPS = (
    'crimson', 'amber', 'indigo', 'ivory', 'golden', 'emerald', 'scarlet', 'silver',
    'round', 'smooth', 'heavy', 'light', 'bright', 'dark', 'crisp', 'soft',
)
DEV_PROPS = ('violet', 'orange', 'white', 'black', 'rough', 'glossy', 'dense', 'thin')


def build_attr_rows(split):
    """Multi-valued & single-valued @attr lessons with counterfactual swaps and reverse realization."""
    dev = split == 'dev'
    rng = random.Random(SEED + (101 if dev else 100))
    entities = DEV_ENTITIES if dev else TRAIN_ENTITIES
    props = DEV_PROPS if dev else TRAIN_PROPS
    rows = []

    count = 36 if dev else 220
    for i in range(count):
        ent = rng.choice(entities)
        ent_cap = ent.capitalize()
        p1, p2 = rng.sample(props, 2)
        plural = ent.endswith('s')
        be = 'are' if plural else 'is'
        q = f'What {be} {ent}?'

        # Multi-valued attribute (with counterfactual property swap!)
        for a, b in ((p1, p2), (p2, p1)):
            if dev:
                text = (
                    f'{ent_cap} {be} {a}, though they can also be {b}. {q}'
                    if plural else f'{ent_cap} {be} {a} and can also be {b}. {q}'
                )
            else:
                text = (
                    f'{ent_cap} {be} {a} but can also be {b}. {q}',
                    f'{ent_cap} {be} {a} and {b}. {q}',
                    f'{ent_cap} {be} {a}, and also {b}. {q}',
                    f'Usually {ent} {be} {a} or {b}. {q}',
                )[i % 4]
            facts = [(ent_cap if text.startswith(ent_cap) else ent, a),
                     (ent_cap if text.startswith(ent_cap) else ent, b)]
            rows.append(old.row('@forward', text, contract.attr_target(facts, ent), 'r13_attr_multi'))
            native = {'kind': 'attr', 'status': 'ANSWER', 'entity': facts[0][0], 'attributes': [a, b]}
            rows.append(old.row('@reverse', contract.reverse_source(native),
                                contract.reverse_attr_target(native), 'r13_rev_attr', {'native': native}))

        # Single-valued attribute
        text_s = f'{ent_cap} {be} {p1}. {q}'
        facts_s = [(ent_cap, p1)]
        rows.append(old.row('@forward', text_s, contract.attr_target(facts_s, ent), 'r13_attr_single'))
        native_s = {'kind': 'attr', 'status': 'ANSWER', 'entity': ent_cap, 'attributes': [p1]}
        rows.append(old.row('@reverse', contract.reverse_source(native_s),
                            contract.reverse_attr_target(native_s), 'r13_rev_attr', {'native': native_s}))
    return rows


def build_subtraction_rows(split):
    """@calc:sub lessons: distance diff, known-distance time diff, and shared missing-distance time diff."""
    dev = split == 'dev'
    rng = random.Random(SEED + (201 if dev else 200))
    subjects = r9_cur.DEV_SUBJECTS if dev else r9_cur.TRAIN_SUBJECTS
    rows = []

    # 1. Simple distance difference (a km - b km -> km)
    for i in range(24 if dev else 140):
        b = rng.randint(15, 45) if dev else rng.randint(5, 35)
        diff = rng.randint(12, 40) if dev else rng.randint(3, 30)
        a = b + diff
        ukm = r9_cur.pick_unit(rng, 'km', dev)
        if dev:
            text = f'Path one spans {a} {ukm} and path two spans {b} {ukm}. Report the distance difference in {ukm}.'
        else:
            text = (
                f'Track A is {a} {ukm} long and Track B is {b} {ukm} long. What is the distance difference in {ukm}?',
                f'One route covers {a} {ukm} while another covers {b} {ukm}. Find the difference in {ukm}.',
            )[i % 2]
        plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'km'}, {'op': 'sub'}], 'unit': 'km'}
        rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r13_sub_dist'))

    # 2. Known-distance arrival time difference (d / v_slow - d / v_fast -> min or h)
    for i in range(28 if dev else 180):
        veh = rng.choice(subjects)
        minutes = (i % 2 == 0)
        if minutes:
            # Pick v_slow, v_fast, d giving integer minutes difference
            pairs = ((60, 120, 60), (40, 60, 120), (30, 60, 60), (45, 90, 90), (50, 100, 50), (80, 120, 120))
            v_slow, v_fast, base_d = rng.choice(pairs)
            mult = rng.randint(2, 4) if dev else rng.randint(1, 3)
            d = base_d * mult
            uout = 'min'
        else:
            v_slow = rng.choice((30, 40, 50, 60))
            v_fast = v_slow * 2
            d = v_fast * (rng.randint(3, 6) if dev else rng.randint(1, 4))
            uout = 'h'
        ukm = r9_cur.pick_unit(rng, 'km', dev)
        usp1 = r9_cur.pick_unit(rng, 'kmph', dev)
        usp2 = r9_cur.pick_unit(rng, 'kmph', dev)
        ut = r9_cur.pick_unit(rng, uout, dev)
        if dev:
            text = (f'Two {veh}s travel a shared {d} {ukm} course. The first holds {v_fast} {usp1} '
                    f'and the second holds {v_slow} {usp2}. State the arrival time difference in {ut}.')
        else:
            text = (
                f'Two {veh}s cover the same {d} {ukm} route. One moves at {v_fast} {usp1} and the other at {v_slow} {usp2}. What is the arrival time difference in {ut}?',
                f'Both {veh}s leave the same point for a goal {d} {ukm} away. The first goes {v_slow} {usp1} and the second goes {v_fast} {usp2}. Find the time difference in {ut}.',
            )[i % 2]
        plan = {
            'kind': 'quantity',
            'steps': [
                {'value': d, 'unit': 'km'}, {'value': v_slow, 'unit': 'kmph'}, {'op': 'div'},
                {'value': d, 'unit': 'km'}, {'value': v_fast, 'unit': 'kmph'}, {'op': 'div'},
                {'op': 'sub'},
            ],
            'unit': uout,
        }
        rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r13_sub_time_known'))

    # 3. Two speeds, SAME origin & destination, MISSING distance -> MISSING_VALUE (km)
    for i in range(28 if dev else 180):
        veh = rng.choice(subjects)
        v1 = rng.randint(70, 130) if dev else rng.randint(50, 120)
        v2 = v1 - rng.randint(10, 30)
        uout = 'min' if i % 2 == 0 else 'h'
        usp1 = r9_cur.pick_unit(rng, 'kmph', dev)
        usp2 = r9_cur.pick_unit(rng, 'kmph', dev)
        ut = r9_cur.pick_unit(rng, uout, dev)
        if dev:
            text = (f'One {veh} runs at {v1} {usp1} while a second {veh} runs at {v2} {usp2}. '
                    f'Both share the same start and finish. Report the arrival time difference in {ut}.')
        else:
            text = (
                f'A {veh} travels on a highway at {v1} {usp1}. Another {veh} travels on a road at {v2} {usp2}. Both roads have the same departing point and lead to the same destination. What is the arrival time difference in {ut}?',
                f'One {veh} moves at {v1} {usp1} and another {veh} moves at {v2} {usp2} between the same origin and destination. What is the time difference in {ut}?',
                f'Two {veh}s start together and head to the same destination, one at {v1} {usp1} and one at {v2} {usp2}. How many {ut} is the arrival time difference?',
            )[i % 3]
        plan = {
            'kind': 'quantity',
            'steps': [
                {'value': None, 'unit': 'km'}, {'value': v2, 'unit': 'kmph'}, {'op': 'div'},
                {'value': None, 'unit': 'km'}, {'value': v1, 'unit': 'kmph'}, {'op': 'div'},
                {'op': 'sub'},
            ],
            'unit': uout,
        }
        rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r13_sub_missing_dist'))

    return rows


def build_datasets(x, a, parent_dir):
    """Combine R11 datasets with R13 @attr and @calc:sub/shared-missing lessons."""
    vocab, base_train, base_dev = r11_cur.build_datasets(x, a, parent_dir)

    splits = {'train': list(base_train), 'dev': list(base_dev)}
    for split in ('train', 'dev'):
        extra = build_attr_rows(split) + build_subtraction_rows(split)
        unique = {tuple(r['source']): r for r in splits[split]}
        for row in extra:
            if len(row['source']) > r13_model.LIMIT or len(row['target']) + 1 > r13_model.MAX_DECODE_TOKENS:
                continue
            target = [tok.casefold() if isinstance(tok, str) and row['mode'] == '@reverse' else tok
                      for tok in row['target']]
            row = dict(row, target=target)
            unique.setdefault(tuple(row['source']), row)
        splits[split] = list(unique.values())

    train = splits['train']
    train_sources = {tuple(r['source']) for r in train}
    dev = [r for r in splits['dev'] if tuple(r['source']) not in train_sources]

    # Rebuild vocab from complete train + all markers
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)
    ops = sorted({proc for _, proc in pairs})
    vocab = old.Vocab(train, ops)
    extra_markers = (
        ['@attr', '@ask_entity', '@quantity', '@lit', '@missing', '@out', '@reject', '@end']
        + [contract.unit_token(u) for u in contract.UNITS]
        + ['@calc:' + op for op in contract.OPERATIONS]
        + ['@basis:stated_rates', '@basis:provided_quantities']
    )
    missing = [m for m in extra_markers if m not in vocab.stoi]
    if missing:
        vocab.itos = vocab.itos + missing
        vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
        vocab.n = len(vocab.itos)

    # Pre-warm spaCy alignment cache once so GPU training runs at full speed
    for row in train + dev:
        r13_model.spacy_align(row['source'])

    return vocab, train, dev


def eval_dev_r13(model, vocab, rows, features, device):
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r13_model.greedy_batch_r13(model, vocab, rows, features, device, corrupt_prob=0.0)
    for row, pred in zip(rows, preds):
        native = row.get('meta', {}).get('native')
        if row['mode'] == '@reverse' and native is not None:
            ok = contract.checked_english(pred, native) is not None
        else:
            ok = old.seq_correct(pred, row)
        g = groups[row['group']]
        g['correct'] += int(ok)
        g['total'] += 1

    fwd_s = [v['correct'] / v['total'] for k, v in groups.items() if not ('reverse' in k or '_rev_' in k)]
    rev_s = [v['correct'] / v['total'] for k, v in groups.items() if ('reverse' in k or '_rev_' in k)]
    fwd_m = sum(fwd_s) / max(1, len(fwd_s))
    rev_m = sum(rev_s) / max(1, len(rev_s))
    combined = 0.65 * fwd_m + 0.35 * rev_m
    return combined, fwd_m, rev_m, dict(groups)


def train_r13(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Train TransducerR13 with spaCy POS/DEP/lemma features, R6 soft_corrupt, and smooth cosine LR."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r13_model.TransducerR13(
        vocab.n, dim=args.dim, nhead=4, num_layers=2, ff_dim=args.dim * 3, dropout=args.dropout
    ).to(device)
    param_count = sum(p.numel() for p in model.parameters())

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)

    fwd_groups = sorted(k for k in by_group if not ('reverse' in k or '_rev_' in k))
    rev_groups = sorted(k for k in by_group if ('reverse' in k or '_rev_' in k))
    old.b.require(fwd_groups and rev_groups, 'Both forward and reverse groups are required.')

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 8)
    train_ac, train_cov = old.academy_features(semantic, train_rows, device)
    dev_ac, dev_cov = old.academy_features(semantic, dev_sample, device)

    cur_lr = args.lr
    optimizer = torch.optim.AdamW(model.parameters(), lr=cur_lr, weight_decay=2e-2)
    warmup = min(250, max(20, args.updates // 12))

    started = time.monotonic()
    deadline = started + args.train_seconds
    log = report['training'] = {
        'seed': SEED,
        'parameters': param_count,
        'selection': 'dev_only 0.65*forward + 0.35*reverse with spaCy POS/DEP/lemma + R6 soft_corrupt',
        'updates': 0,
        'rollbacks': 0,
        'corrupt_prob': args.corrupt_prob,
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
    rev_floor_reached = False
    eval_every = max(150, args.eval_every)

    for step in range(1, args.updates + 1):
        if time.monotonic() >= deadline:
            break
        if step <= warmup:
            step_lr = cur_lr * (step / warmup)
        else:
            prog = (step - warmup) / max(1, args.updates - warmup)
            step_lr = cur_lr * (0.08 + 0.92 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in optimizer.param_groups:
            pg['lr'] = step_lr

        model.train()
        indices = []
        for slot in range(args.batch):
            grp = next(rev_cycle if slot % 4 == 0 else fwd_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, up, ud, ng_ids, ng_off, ac, dec_in, gold_v, is_cp, cp_mask = r13_model.pack_batch_r13(
            vocab, chosen, train_ac[indices], device, word_dropout=args.word_dropout, rng=rng
        )
        logits2, logits1 = model(s, sh, up, ud, ng_ids, ng_off, ac, dec_in, corrupt_prob=args.corrupt_prob)
        loss2 = r9_model.pointer_marginal_loss(logits2, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss1 = r9_model.pointer_marginal_loss(logits1, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss = loss2 + 0.5 * loss1
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R13 training.')

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        log['updates'] = step

        if step == 1 or step % eval_every == 0 or step == args.updates:
            score, fwd_m, rev_m, counts = eval_dev_r13(model, vocab, dev_sample, dev_ac, device)
            if rev_m >= 0.95:
                rev_floor_reached = True
            catastrophic = (
                best_state is not None
                and step > warmup
                and ((rev_floor_reached and rev_m < 0.90) or (score < best_score - 0.05))
            )
            log['dev'].append({
                'step': step,
                'loss': round(float(loss.item()), 5),
                'lr': round(step_lr, 6),
                'combined': round(score, 4),
                'forward_macro': round(fwd_m, 4),
                'reverse_macro': round(rev_m, 4),
                'rollback': catastrophic,
                'groups': counts,
            })
            print(
                f'R13 step {step}/{args.updates} | loss={loss.item():.4f} | '
                f'dev fwd={fwd_m:.1%} rev={rev_m:.1%} comb={score:.1%}'
                + (' [ROLLBACK]' if catastrophic else ''),
                flush=True,
            )
            if catastrophic:
                model.load_state_dict(best_state, strict=True)
                cur_lr = max(args.lr / 8.0, cur_lr * 0.5)
                log['rollbacks'] += 1
            elif score > best_score:
                best_score = score
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                log['selected_step'] = step
                log['best_combined'] = round(score, 4)
                log['best_forward_macro'] = round(fwd_m, 4)
                log['best_reverse_macro'] = round(rev_m, 4)

    old.b.require(best_state is not None, 'No R13 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=True)
    return model.eval().requires_grad_(False)
