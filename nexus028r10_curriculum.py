"""NEXUS-028R10 curriculum with R6-style corrupted-draft refinement and Academy rollback.

Teaches:
1. @forward (English -> typed native plan) with broad combinatorial clause/unit order.
2. @refine (English + '@draft' + clean/corrupted draft -> repaired typed native plan),
   directly modeling NEXUS-005R6 soft_corrupt recovery.
3. @reverse (native result -> English).
4. Academy-style safe-step rollback + LR halving on dev regression.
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
import nexus028r9_curriculum as r9_cur
import nexus028r9_model as r9_model
import nexus028r10_model as r10_model


SEED = 28100
ALL_UNITS = tuple(contract.unit_token(u) for u in contract.UNITS)
ALL_OPS = tuple('@calc:' + op for op in contract.OPERATIONS)


def corrupt_draft(target, rng):
    """Synthesize a realistic corrupted draft (R6 soft_corrupt analogue) from a target plan."""
    lit = list(old.literal(target))
    if not lit:
        return lit
    kind = lit[0]

    if kind == '@quantity':
        mode = rng.randrange(4)
        # Mode 0: swap a unit marker on a @lit or @out
        if mode == 0:
            unit_idxs = [i for i, t in enumerate(lit) if t.startswith('@unit:')]
            if unit_idxs:
                idx = rng.choice(unit_idxs)
                alts = [u for u in ALL_UNITS if u != lit[idx]]
                lit[idx] = rng.choice(alts)
                return lit
        # Mode 1: swap @calc:op (e.g. div <-> mul)
        if mode == 1:
            op_idxs = [i for i, t in enumerate(lit) if t.startswith('@calc:')]
            if op_idxs:
                idx = rng.choice(op_idxs)
                alts = [o for o in ALL_OPS if o != lit[idx]]
                lit[idx] = rng.choice(alts)
                return lit
        # Mode 2: drop second leg on two-leg plan OR duplicate single leg
        if mode == 2:
            if lit.count('@calc:mul') == 2 and '@calc:add' in lit:
                # Truncate to first leg only
                first_mul = lit.index('@calc:mul')
                return lit[:first_mul + 1] + ['@out', '@unit:km', '@end']
            if lit.count('@calc:mul') == 1 and '@out' in lit:
                # Duplicate the single leg into a bogus 2-leg sum
                out_i = lit.index('@out')
                body = lit[1:out_i]
                return ['@quantity', *body, *body, '@calc:add', *lit[out_i:]]
        # Mode 3: corrupt unit + op together (like I06: div->mul, h->km, km->min)
        unit_idxs = [i for i, t in enumerate(lit) if t.startswith('@unit:')]
        for idx in unit_idxs[:2]:
            alts = [u for u in ALL_UNITS if u != lit[idx]]
            lit[idx] = rng.choice(alts)
        op_idxs = [i for i, t in enumerate(lit) if t.startswith('@calc:')]
        if op_idxs:
            lit[op_idxs[0]] = rng.choice(ALL_OPS)
        return lit

    if kind == '@class':
        # Corrupt @ask role by swapping it with another role from @fact
        fact_roles = [lit[i + 2] for i in range(1, len(lit) - 2) if lit[i] == '@fact']
        ask_idxs = [i + 1 for i in range(1, len(lit) - 1) if lit[i] == '@ask']
        if fact_roles and ask_idxs:
            idx = rng.choice(ask_idxs)
            alts = [r for r in fact_roles if r != lit[idx]]
            if alts:
                lit[idx] = rng.choice(alts)
                return lit

    # Generic fallback: drop a middle token
    if len(lit) > 4:
        cut = rng.randrange(1, len(lit) - 2)
        del lit[cut]
    return lit


def build_extra_composition_rows(split):
    """Add extra single-sentence two-leg & duration phrasings (strictly disjoint train/dev)."""
    dev = split == 'dev'
    rng = random.Random(SEED + (401 if dev else 400))
    subjects = r9_cur.DEV_SUBJECTS if dev else r9_cur.TRAIN_SUBJECTS
    rows = []

    for i in range(28 if dev else 180):
        veh = rng.choice(subjects)
        m = rng.randint(11, 19) if dev else rng.randint(2, 10)
        k = rng.randint(6, 12) if dev else rng.randint(2, 6)
        c = rng.randint(14, 24) if dev else rng.randint(3, 13)
        d = rng.randint(4, 7) if dev else rng.randint(2, 5)

        # Single-sentence two-legs with 'and then' / 'before spending'
        a, b = m * 3, k
        ans = a * b + c * d
        u1, h1 = r9_cur.pick_unit(rng, 'kmph', dev), r9_cur.pick_unit(rng, 'h', dev)
        u2, h2 = r9_cur.pick_unit(rng, 'kmph', dev), r9_cur.pick_unit(rng, 'h', dev)
        uk = r9_cur.pick_unit(rng, 'km', dev)
        if dev:
            text = f'The {veh} logs {b} {h1} at {a} {u1} and afterwards {d} {h2} at {c} {u2}. State total {uk}.'
        else:
            tpl = (
                f'A {veh} spends {b} {h1} at {a} {u1} and then {d} {h2} at {c} {u2}. What is the total distance in {uk}?',
                f'A {veh} runs {b} {h1} at {a} {u1} and next {d} {h2} at {c} {u2}. How many {uk} in total?',
                f'Moving at {a} {u1} for {b} {h1} and then at {c} {u2} for {d} {h2}, how many {uk} does the {veh} cover?',
            )[i % 3]
            text = tpl
        plan = {
            'kind': 'quantity',
            'steps': [
                {'value': a, 'unit': 'kmph'}, {'value': b, 'unit': 'h'}, {'op': 'mul'},
                {'value': c, 'unit': 'kmph'}, {'value': d, 'unit': 'h'}, {'op': 'mul'},
                {'op': 'add'},
            ],
            'unit': 'km',
        }
        rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r10_two_legs_inline'))

        # Duration in hours with "must cover X km at Y km/h. How many hours..."
        sp = m * 4
        dist = sp * k
        ukm, usp, uh = r9_cur.pick_unit(rng, 'km', dev), r9_cur.pick_unit(rng, 'kmph', dev), r9_cur.pick_unit(rng, 'h', dev)
        if dev:
            dtext = f'The {veh} must cross {dist} {ukm} at {sp} {usp}. How many {uh} are required?'
        else:
            dtext = (
                f'A {veh} must cover {dist} {ukm} at {sp} {usp}. How many {uh} will the trip take?',
                f'A {veh} travels {dist} {ukm} at a steady {sp} {usp}. How many {uh} does it take?',
                f'To cover {dist} {ukm} at {sp} {usp}, how many {uh} will the {veh} need?',
            )[i % 3]
        dplan = {'kind': 'quantity', 'steps': [{'value': dist, 'unit': 'km'}, {'value': sp, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'h'}
        rows.append(old.row('@forward', dtext, contract.quantity_target(dplan), 'r10_dur_h'))

    return rows


def build_refinement_rows(forward_rows, split):
    """Build @refine rows (50% clean draft preservation, 50% corrupted draft recovery)."""
    rng = random.Random(SEED + (501 if split == 'dev' else 500))
    refine_rows = []
    for row in forward_rows:
        if row['mode'] != '@forward':
            continue
        tgt = row['target']
        if not tgt or tgt[0] not in ('@quantity', '@class'):
            continue
        # Subsample in train so refine doesn't overwhelm memory while covering every family
        if split == 'train' and rng.random() > 0.55:
            continue
        is_corrupt = rng.random() < 0.60
        draft = corrupt_draft(tgt, rng) if is_corrupt else list(old.literal(tgt))
        src = ['@refine', *row['source'][1:], '@draft', *draft]
        if len(src) > r10_model.LIMIT:
            continue
        grp = ('r10_refine_corrupt_' if is_corrupt else 'r10_refine_clean_') + tgt[0][1:]
        refine_rows.append({
            'mode': '@refine',
            'source': src,
            'target': tgt,
            'group': grp,
            'meta': {'corrupted': is_corrupt, 'orig_group': row['group']},
        })
    return refine_rows


def build_datasets(x, a, parent_dir):
    """Build disjoint train/dev datasets for @forward, @refine, and @reverse."""
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)

    splits = {}
    for split in ('train', 'dev'):
        historic = r3_cur.lessons(x, a, pairs, split)
        novel = (
            r9_cur.build_combinatorial_quantity_rows(split)
            + build_extra_composition_rows(split)
            + r8_cur.build_role_rows(split)
            + r8_cur.build_abstention_rows(split)
        )
        base_rows = []
        unique = {}
        ambiguous = set()
        for row in historic + novel:
            if len(row['source']) > r10_model.INPUT_LIMIT or len(row['target']) + 1 > r10_model.MAX_DECODE_TOKENS:
                continue
            target = [tok.casefold() if isinstance(tok, str) and row['mode'] == '@reverse' else tok
                      for tok in row['target']]
            row = dict(row, target=target)
            key = tuple(row['source'])
            if key in unique and unique[key]['target'] != target:
                ambiguous.add(key)
            unique.setdefault(key, row)
        base_rows = [row for key, row in unique.items() if key not in ambiguous]
        ref_rows = build_refinement_rows(base_rows, split)
        splits[split] = base_rows + ref_rows

    train = splits['train']
    train_sources = {tuple(r['source']) for r in train}
    dev = [r for r in splits['dev'] if tuple(r['source']) not in train_sources]

    ops = sorted({proc for _, proc in pairs})
    vocab = old.Vocab(train, ops)
    extra_markers = (
        ['@refine', '@draft', '@quantity', '@lit', '@missing', '@out', '@reject', '@end']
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
    """Evaluate dev macro separately for forward, refine (corrupt/clean), and reverse."""
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r10_model.greedy_batch_r10(model, vocab, rows, features, device)
    for row, pred in zip(rows, preds):
        native = row.get('meta', {}).get('native')
        if row['mode'] == '@reverse' and native is not None:
            ok = contract.checked_english(pred, native) is not None
        else:
            ok = old.seq_correct(pred, row)
        g = groups[row['group']]
        g['correct'] += int(ok)
        g['total'] += 1

    fwd_s = [v['correct'] / v['total'] for k, v in groups.items() if not ('reverse' in k or '_rev_' in k or 'refine' in k)]
    ref_s = [v['correct'] / v['total'] for k, v in groups.items() if 'refine' in k]
    rev_s = [v['correct'] / v['total'] for k, v in groups.items() if ('reverse' in k or '_rev_' in k)]

    fwd_m = sum(fwd_s) / max(1, len(fwd_s))
    ref_m = sum(ref_s) / max(1, len(ref_s))
    rev_m = sum(rev_s) / max(1, len(rev_s))
    combined = 0.45 * fwd_m + 0.30 * ref_m + 0.25 * rev_m
    return combined, fwd_m, ref_m, rev_m, dict(groups)


def _academy_rows(rows):
    """Extract raw text rows for frozen Academy feature extraction (stripping '@draft' tail)."""
    out = []
    for r in rows:
        if r['mode'] == '@refine':
            lim = r10_model.copy_span_limit(r['source'])
            out.append({**r, 'mode': '@forward', 'source': ['@forward', *r['source'][1:lim]]})
        else:
            out.append(r)
    return out


def train_model(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Train TransducerR10 with R6-style refinement, pointer marginalization, and Academy rollback."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r10_model.TransducerR10(
        vocab.n, dim=args.dim, nhead=4, num_layers=2, ff_dim=args.dim * 3, dropout=args.dropout
    ).to(device)
    param_count = sum(p.numel() for p in model.parameters())

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)

    fwd_groups = sorted(k for k in by_group if not ('reverse' in k or '_rev_' in k or 'refine' in k))
    ref_groups = sorted(k for k in by_group if 'refine' in k)
    rev_groups = sorted(k for k in by_group if ('reverse' in k or '_rev_' in k))
    old.b.require(fwd_groups and ref_groups and rev_groups, 'Forward, refine, and reverse groups are all required.')

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 8)
    train_ac, train_cov = old.academy_features(semantic, _academy_rows(train_rows), device)
    dev_ac, dev_cov = old.academy_features(semantic, _academy_rows(dev_sample), device)

    cur_lr = args.lr
    optimizer = torch.optim.AdamW(model.parameters(), lr=cur_lr, weight_decay=2e-2)
    warmup = min(250, max(20, args.updates // 12))

    started = time.monotonic()
    deadline = started + args.train_seconds
    log = report['training'] = {
        'seed': SEED,
        'parameters': param_count,
        'selection': 'dev_only 0.45*forward + 0.30*refine + 0.25*reverse with Academy-style rollback',
        'updates': 0,
        'rollbacks': 0,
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
    ref_cycle = cycle(ref_groups)
    rev_cycle = cycle(rev_groups)
    best_state = None
    best_score = -1.0
    rev_floor_reached = False
    eval_every = max(100, args.eval_every)

    for step in range(1, args.updates + 1):
        if time.monotonic() >= deadline:
            break
        # Linear warmup, then cosine decay scaled by current Academy-adjusted cur_lr
        if step <= warmup:
            step_lr = cur_lr * (step / warmup)
        else:
            prog = (step - warmup) / max(1, args.updates - warmup)
            step_lr = cur_lr * (0.10 + 0.90 * 0.5 * (1.0 + math.cos(math.pi * prog)))
        for pg in optimizer.param_groups:
            pg['lr'] = step_lr

        model.train()
        # 50% forward, 25% refine (corrupt/clean recovery), 25% reverse
        indices = []
        for slot in range(args.batch):
            mod = slot % 4
            if mod in (0, 1):
                grp = next(fwd_cycle)
            elif mod == 2:
                grp = next(ref_cycle)
            else:
                grp = next(rev_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, ng_ids, ng_off, ac, dec_in, gold_v, is_cp, cp_mask = r10_model.pack_batch_r10(
            vocab, chosen, train_ac[indices], device, word_dropout=args.word_dropout, rng=rng
        )
        logits = model(s, sh, ng_ids, ng_off, ac, dec_in)
        loss = r9_model.pointer_marginal_loss(logits, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.05)
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R10 training.')

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        log['updates'] = step

        if step == 1 or step % eval_every == 0 or step == args.updates:
            score, fwd_m, ref_m, rev_m, counts = eval_dev(model, vocab, dev_sample, dev_ac, device)
            if rev_m >= 0.95:
                rev_floor_reached = True
            regressed = (
                best_state is not None
                and step > warmup
                and ((rev_floor_reached and rev_m < 0.92) or (score < best_score - 0.03))
            )
            log['dev'].append({
                'step': step,
                'loss': round(float(loss.item()), 5),
                'lr': round(step_lr, 6),
                'combined': round(score, 4),
                'forward_macro': round(fwd_m, 4),
                'refine_macro': round(ref_m, 4),
                'reverse_macro': round(rev_m, 4),
                'rollback': regressed,
                'groups': counts,
            })
            print(
                f'R10 step {step}/{args.updates} | loss={loss.item():.4f} | '
                f'dev fwd={fwd_m:.1%} ref={ref_m:.1%} rev={rev_m:.1%} comb={score:.1%}'
                + (' [ROLLBACK]' if regressed else ''),
                flush=True,
            )
            if regressed:
                model.load_state_dict(best_state, strict=True)
                cur_lr = max(args.lr / 16.0, cur_lr * 0.5)
                log['rollbacks'] += 1
            elif score > best_score:
                best_score = score
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                log['selected_step'] = step
                log['best_combined'] = round(score, 4)
                log['best_forward_macro'] = round(fwd_m, 4)
                log['best_refine_macro'] = round(ref_m, 4)
                log['best_reverse_macro'] = round(rev_m, 4)

    old.b.require(best_state is not None, 'No R10 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=True)
    return model.eval().requires_grad_(False)
