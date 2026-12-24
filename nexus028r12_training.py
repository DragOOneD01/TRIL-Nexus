"""NEXUS-028R12: Stable unified balanced training for TransducerR11 (R6 Latent Soft Feedback).

Combines:
- TransducerR11 architecture (Pass-1 -> continuous Soft Token Feedback -> soft_corrupt=0.25 -> Pass-2)
- Full R11 curriculum (combinatorial quantities + duration_min boost + inline two-legs + roles + greetings)
- Smooth cosine schedule (6e-4 -> 6e-5) with non-suffocating Academy safety guard (rollback only on
  genuine catastrophic regression: rev < 0.90 or combined drop > 0.05).
"""

from collections import defaultdict
from itertools import cycle
import math
import random
import time

import torch

import nexus028 as old
import nexus028r3_contract as contract
import nexus028r9_model as r9_model
import nexus028r11_model as r11_model


SEED = 28122


def eval_dev_r12(model, vocab, rows, features, device):
    """Evaluate dev macro separately for forward and reverse using Pass-2 refined logits."""
    groups = defaultdict(lambda: {'correct': 0, 'total': 0})
    preds = r11_model.greedy_batch_r11(model, vocab, rows, features, device, corrupt_prob=0.0)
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


def train_stable_soft(args, vocab, semantic, train_rows, dev_rows, device, report):
    """Train TransducerR11 with smooth cosine LR, R6 soft_corrupt=0.25, and safe rollback guard."""
    torch.manual_seed(SEED)
    rng = random.Random(SEED)

    model = r11_model.TransducerR11(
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
        'selection': 'dev_only 0.65*forward + 0.35*reverse with R6 soft_corrupt=0.25 and catastrophic rollback guard',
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
        # 75% forward groups, 25% reverse groups
        indices = []
        for slot in range(args.batch):
            grp = next(rev_cycle if slot % 4 == 0 else fwd_cycle)
            indices.append(rng.choice(by_group[grp]))
        chosen = [train_rows[i] for i in indices]
        s, sh, ng_ids, ng_off, ac, dec_in, gold_v, is_cp, cp_mask = r9_model.pack_batch_r9(
            vocab, chosen, train_ac[indices], device, word_dropout=args.word_dropout, rng=rng
        )
        logits2, logits1 = model(s, sh, ng_ids, ng_off, ac, dec_in, corrupt_prob=args.corrupt_prob)
        loss2 = r9_model.pointer_marginal_loss(logits2, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss1 = r9_model.pointer_marginal_loss(logits1, vocab.n, gold_v, is_cp, cp_mask, label_smoothing=0.04)
        loss = loss2 + 0.5 * loss1
        old.b.require(torch.isfinite(loss).item(), 'Non-finite loss during R12 training.')

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        log['updates'] = step

        if step == 1 or step % eval_every == 0 or step == args.updates:
            score, fwd_m, rev_m, counts = eval_dev_r12(model, vocab, dev_sample, dev_ac, device)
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
                f'R12 step {step}/{args.updates} | loss={loss.item():.4f} | '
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

    old.b.require(best_state is not None, 'No R12 checkpoint selected on dev.')
    log['seconds'] = round(time.monotonic() - started, 2)
    log['budget_exhausted'] = log['updates'] < args.updates
    model.load_state_dict(best_state, strict=True)
    return model.eval().requires_grad_(False)
