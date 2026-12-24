"""NEXUS-028R11 Academy sequential lesson-by-lesson curriculum + R6 Soft Feedback training.

Implements the verified TRIL Academy methodology (nexus_academy_learn.py):
- Ordered lessons:
    1. reverse_and_social: all @reverse groups + research + single/multi-word greetings (@reject).
    2. quantity_core: all single-step quantity families (including strong duration_min/h coverage).
    3. composition_and_roles: two_legs, roles, counterfactuals, roles_morph, class, math, road.
    4. soft_corrupt_consolidation: full-system R6 soft_corrupt (prob=0.30) consolidation.
- Per-lesson mastery floors with immediate rollback + LR halving on any floor regression.
- R6 dual loss: L(refined) + 0.5 * L(coarse) with pointer marginalization.
"""

from collections import defaultdict
from itertools import cycle
import random
import time

import torch

import nexus028 as old
import nexus028r3_contract as contract
import nexus028r3_curriculum as r3_cur
import nexus028r8_curriculum as r8_cur
import nexus028r9_curriculum as r9_cur
import nexus028r9_model as r9_model
import nexus028r10_curriculum as r10_cur
import nexus028r11_model as r11_model


SEED = 28111


def build_social_abstention_rows(split):
    """Natural greetings, acknowledgements, and incomplete utterances -> @reject @end."""
    if split == 'dev':
        stems = (
            'hey', 'good evening', 'carry on please', 'there is more context',
            'wait a moment', 'not sure yet', 'goodbye', 'okay', 'sure thing',
        )
    else:
        stems = (
            'hello', 'hi', 'hey there', 'good morning', 'good afternoon', 'hello there',
            'thanks', 'thank you', 'thanks for the help', 'bye', 'see you', 'ok', 'yes', 'no',
            'all right', 'please continue', 'can you repeat that', 'hold on',
            'let us change the topic', 'i will check later', 'sounds reasonable',
        )
    return [old.row('@forward', s + end, ['@reject', '@end'], 'r11_reject')
            for s in stems for end in ('', '.', '!', '?')]


def build_duration_min_boost(split):
    """Focused combinatorial duration-in-minutes phrasings (strictly disjoint train/dev/exam)."""
    dev = split == 'dev'
    rng = random.Random(SEED + (601 if dev else 600))
    subjects = r9_cur.DEV_SUBJECTS if dev else r9_cur.TRAIN_SUBJECTS
    rows = []
    for i in range(28 if dev else 180):
        veh = rng.choice(subjects)
        ans = rng.choice((15, 20, 30, 40, 45, 50) if dev else (10, 12, 15, 20, 25, 30, 36, 40, 45))
        import math
        step = 60 // math.gcd(60, ans)
        mult = rng.randint(4, 10) if dev else rng.randint(2, 8)
        b = step * mult * (3 if step <= 3 else 1)
        a = (b * ans) // 60
        ukm = r9_cur.pick_unit(rng, 'km', dev)
        usp = r9_cur.pick_unit(rng, 'kmph', dev)
        umin = r9_cur.pick_unit(rng, 'min', dev)
        if dev:
            text = f'The next terminal lies {a} {ukm} ahead. Keeping {b} {usp}, how many {umin} are needed?'
        else:
            text = (
                f'The next depot is {a} {ukm} down the route. If the {veh} keeps a constant {b} {usp}, how many {umin} will it take?',
                f'A checkpoint sits {a} {ukm} away. Holding a steady {b} {usp}, how many {umin} will the {veh} take to reach it?',
                f'The {veh} has {a} {ukm} to travel at a constant {b} {usp}. How many {umin} will it take?',
            )[i % 3]
        plan = {'kind': 'quantity', 'steps': [{'value': a, 'unit': 'km'}, {'value': b, 'unit': 'kmph'}, {'op': 'div'}], 'unit': 'min'}
        rows.append(old.row('@forward', text, contract.quantity_target(plan), 'r11_dur_min'))
    return rows


def build_datasets(x, a, parent_dir):
    """Build disjoint train/dev datasets covering all historical + R11 lessons."""
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)

    splits = {}
    for split in ('train', 'dev'):
        historic = r3_cur.lessons(x, a, pairs, split)
        novel = (
            r9_cur.build_combinatorial_quantity_rows(split)
            + r10_cur.build_extra_composition_rows(split)
            + build_duration_min_boost(split)
            + r8_cur.build_role_rows(split)
            + build_social_abstention_rows(split)
        )
        unique = {}
        ambiguous = set()
        for row in historic + novel:
            if len(row['source']) > r11_model.LIMIT or len(row['target']) + 1 > r11_model.MAX_DECODE_TOKENS:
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


def lesson_bucket(group_name):
    """Map each curriculum group to its Academy sequential lesson stage."""
    if 'reverse' in group_name or '_rev_' in group_name or group_name in ('research', 'r11_reject'):
        return 'L1_reverse_social'
    if (group_name.startswith(('r9_qty_', 'quantity_', 'r10_dur_', 'r11_dur_'))
            and 'two_legs' not in group_name):
        return 'L2_quantity_core'
    return 'L3_composition_roles'


def eval_lessons(model, vocab, dev_rows, dev_ac, device, corrupt_prob=0.0):
    """Evaluate dev macro per Academy lesson AND per sub-group."""
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r11_model.greedy_batch_r11(model, vocab, dev_rows, dev_ac, device, corrupt_prob=corrupt_prob)
    for row, pred in zip(dev_rows, preds):
        native = row.get('meta', {}).get('native')
        if row['mode'] == '@reverse' and native is not None:
            ok = contract.checked_english(pred, native) is not None
        else:
            ok = old.seq_correct(pred, row)
        g = groups[row['group']]
        g['correct'] += int(ok)
        g['total'] += 1

    by_lesson = defaultdict(list)
    for gname, stats in groups.items():
        by_lesson[lesson_bucket(gname)].append(stats['correct'] / max(1, stats['total']))
    lesson_scores = {k: sum(v) / len(v) for k, v in by_lesson.items()}
    overall = sum(lesson_scores.values()) / max(1, len(lesson_scores))
    return overall, lesson_scores, dict(groups)


def train_academy_soft(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Sequential Academy lesson-by-lesson training with R6 soft_corrupt & safe rollback."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r11_model.TransducerR11(
        vocab.n, dim=args.dim, nhead=4, num_layers=2, ff_dim=args.dim * 3, dropout=args.dropout
    ).to(device)
    param_count = sum(p.numel() for p in model.parameters())

    by_group = defaultdict(list)
    for idx, row in enumerate(train_rows):
        by_group[row['group']].append(idx)

    lesson_groups = defaultdict(list)
    for g in sorted(by_group):
        lesson_groups[lesson_bucket(g)].append(g)

    dev_sample = old.sample_balanced(rng.sample(dev_rows, len(dev_rows)), 8)
    train_ac, train_cov = old.academy_features(semantic, train_rows, device)
    dev_ac, dev_cov = old.academy_features(semantic, dev_sample, device)

    # Ordered Academy curriculum stages (exact spirit of nexus_academy_learn.py)
    stages = [
        ('L1_reverse_social', 600, 0.96, 0.15),
        ('L2_quantity_core', 1200, 0.88, 0.25),
        ('L3_composition_roles', 1200, 0.85, 0.25),
        ('L4_soft_corrupt_consolidation', 900, 0.90, 0.35),
    ]

    started = time.monotonic()
    deadline = started + args.train_seconds
    log = report['training'] = {
        'seed': SEED,
        'parameters': param_count,
        'selection': 'Academy sequential lessons + per-lesson floor rollback + R6 soft_corrupt dual loss',
        'updates': 0,
        'rollbacks': 0,
        'train_rows': len(train_rows),
        'dev_rows': len(dev_rows),
        'dev_sample_rows': len(dev_sample),
        'academy_train_rows': train_cov,
        'academy_dev_rows': dev_cov,
        'vocab_size': vocab.n,
        'stages': [],
    }

    floors = {}
    mastered_groups = []
    global_step = 0
    best_overall_state = None
    best_overall_score = -1.0

    for stage_name, max_steps, target_acc, corrupt_p in stages:
        if time.monotonic() >= deadline:
            break
        if stage_name == 'L4_soft_corrupt_consolidation':
            active_groups = sorted(by_group.keys())
            replay_groups = []
        else:
            active_groups = sorted(lesson_groups[stage_name])
            replay_groups = list(mastered_groups)

        act_cyc = cycle(active_groups)
        rep_cyc = cycle(replay_groups) if replay_groups else None
        cur_lr = args.lr if stage_name != 'L4_soft_corrupt_consolidation' else args.lr * 0.5
        optimizer = torch.optim.AdamW(model.parameters(), lr=cur_lr, weight_decay=2e-2)

        stage_log = {'stage': stage_name, 'corrupt_prob': corrupt_p, 'rollbacks': 0, 'history': []}
        log['stages'].append(stage_log)

        best_stage_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        best_stage_score = -1.0
        eval_every = max(150, args.eval_every)

        for local_step in range(1, max_steps + 1):
            if time.monotonic() >= deadline:
                break
            global_step += 1
            model.train()

            # 65% current lesson, 35% consolidation replay of previously mastered lessons
            indices = []
            for slot in range(args.batch):
                if rep_cyc is not None and slot % 3 == 0:
                    grp = next(rep_cyc)
                else:
                    grp = next(act_cyc)
                indices.append(rng.choice(by_group[grp]))
            chosen = [train_rows[i] for i in indices]
            s, sh, ng_ids, ng_off, ac, dec_in, gold_v, is_cp, cp_mask = r9_model.pack_batch_r9(
                vocab, chosen, train_ac[indices], device, word_dropout=args.word_dropout, rng=rng
            )
            logits2, logits1 = model(s, sh, ng_ids, ng_off, ac, dec_in, corrupt_prob=corrupt_p)
            # Exact R6 dual loss: 1.0 * L(refined) + 0.5 * L(coarse)
            loss2 = r9_model.pointer_marginal_loss(logits2, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
            loss1 = r9_model.pointer_marginal_loss(logits1, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
            loss = loss2 + 0.5 * loss1
            old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R11 training.')

            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            log['updates'] = global_step

            if local_step % eval_every == 0 or local_step == max_steps:
                overall, lscores, gcounts = eval_lessons(model, vocab, dev_sample, dev_ac, device)
                cur_metric = overall if stage_name == 'L4_soft_corrupt_consolidation' else lscores.get(stage_name, 0.0)
                # Academy floor safety check: no previously mastered lesson may drop > 3% below its floor
                floors_ok = all(lscores.get(k, 0.0) >= max(0.0, v - 0.03) for k, v in floors.items())
                improved = cur_metric >= best_stage_score
                safe_accept = floors_ok and (improved or best_stage_score < 0)

                stage_log['history'].append({
                    'global_step': global_step,
                    'local_step': local_step,
                    'loss': round(float(loss.item()), 5),
                    'lr': round(cur_lr, 6),
                    'overall': round(overall, 4),
                    'lessons': {k: round(v, 4) for k, v in lscores.items()},
                    'safe': safe_accept,
                })
                lstr = ' '.join(f'{k[:2]}={v:.1%}' for k, v in sorted(lscores.items()))
                print(
                    f'R11 [{stage_name}] step {local_step}/{max_steps} (g={global_step}) | '
                    f'loss={loss.item():.4f} | {lstr} | all={overall:.1%}'
                    + ('' if safe_accept else ' [ROLLBACK]'),
                    flush=True,
                )

                if safe_accept:
                    best_stage_score = cur_metric
                    best_stage_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                    if overall > best_overall_score:
                        best_overall_score = overall
                        best_overall_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
                        log['selected_step'] = global_step
                        log['best_overall'] = round(overall, 4)
                        log['best_lessons'] = {k: round(v, 4) for k, v in lscores.items()}
                else:
                    # Immediate Academy rollback + LR halving
                    model.load_state_dict(best_stage_state, strict=True)
                    cur_lr = max(args.lr / 32.0, cur_lr * 0.5)
                    for pg in optimizer.param_groups:
                        pg['lr'] = cur_lr
                    stage_log['rollbacks'] += 1
                    log['rollbacks'] += 1

                # Early mastery exit for stages 1-3 (Academy efficiency, not brute force!)
                if stage_name != 'L4_soft_corrupt_consolidation' and floors_ok and cur_metric >= target_acc and local_step >= 300:
                    stage_log['early_mastered'] = True
                    break

        model.load_state_dict(best_stage_state, strict=True)
        if stage_name != 'L4_soft_corrupt_consolidation':
            _, final_ls, _ = eval_lessons(model, vocab, dev_sample, dev_ac, device)
            floors[stage_name] = final_ls.get(stage_name, 0.0)
            mastered_groups.extend(active_groups)

    old.b.require(best_overall_state is not None, 'No R11 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = time.monotonic() >= deadline
    model.load_state_dict(best_overall_state, strict=True)
    return model.eval().requires_grad_(False)
