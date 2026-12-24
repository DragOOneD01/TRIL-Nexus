"""Bounded training and dev-only selection for the 028R3 translator."""

from collections import defaultdict
from copy import deepcopy
from itertools import cycle
import random
import time

import torch
from torch.nn import functional as F

import nexus028 as old
import nexus028r3_curriculum as curriculum


SEED = 28303


def build_training_data(x, a, baseline_vocab, parent_dir):
    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)
    train = curriculum.lessons(x, a, pairs, 'train')
    seen = {tuple(row['source']) for row in train}
    dev = [row for row in curriculum.lessons(x, a, pairs, 'dev') if tuple(row['source']) not in seen]
    discovered = old.Vocab(train, sorted({proc for _, proc in pairs}))
    vocab = deepcopy(baseline_vocab)
    vocab.itos = baseline_vocab.itos + sorted(set(discovered.itos) - set(baseline_vocab.itos))
    vocab.stoi = {token: i for i, token in enumerate(vocab.itos)}
    vocab.n = len(vocab.itos)
    return vocab, train, dev


def initialize(vocab, baseline):
    model = old.Transducer(vocab.n, dim=baseline.dim).to(next(baseline.parameters()).device)
    state = model.state_dict()
    previous = baseline.state_dict()
    for key in state:
        if key in ('word.weight', 'out.weight', 'out.bias'):
            state[key][:baseline.v].copy_(previous[key])
        else:
            state[key].copy_(previous[key])
    model.load_state_dict(state, strict=True)
    return model


def score_dev(model, vocab, rows, features, device):
    totals = defaultdict(lambda: {'correct': 0, 'total': 0})
    proposals = old.generate(model, vocab, rows, features, device, maxlen=80)
    for row, proposal in zip(rows, proposals):
        group = totals[row['group']]
        group['total'] += 1
        group['correct'] += old.seq_correct(proposal, row)
    score = sum(g['correct'] / g['total'] for g in totals.values()) / len(totals)
    return score, dict(totals)


def train_translator(args, baseline, vocab, semantic, training, dev, report):
    torch.manual_seed(SEED)
    rng = random.Random(SEED)
    model = initialize(vocab, baseline)
    device = next(model.parameters()).device
    learning = report['training'] = {'seed': SEED, 'selection': 'balanced dev autoregressive macro accuracy',
                                     'train_rows': len(training), 'dev_rows': len(dev), 'history': [], 'updates': 0}
    pools = defaultdict(list)
    for index, row in enumerate(training):
        pools[row['group']].append(index)
    legacy = sorted(key for key in pools if not key.startswith(('quantity_', 'roles')))
    new = sorted(set(pools) - set(legacy))
    old.b.require(legacy and new and dev, 'Both historical replay and new lessons are required.')
    dev_rows = old.sample_balanced(rng.sample(dev, len(dev)), 6)
    expected_groups = set(pools) - {'reverse_status'}
    dev_groups = {row['group'] for row in dev_rows}
    old.b.require(expected_groups <= dev_groups, 'A trainable group is missing from development data.')
    deadline = time.monotonic() + args.train_seconds
    vectors, learning['academy_train_rows'] = old.academy_features(semantic, training, device)
    dev_vectors, learning['academy_dev_rows'] = old.academy_features(semantic, dev_rows, device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4)
    best = None
    best_score = -1.0
    interval = 100
    replay_groups, novel_groups = cycle(legacy), cycle(new)
    for step in range(1, args.updates + 1):
        if time.monotonic() >= deadline:
            break
        model.train()
        indices = []
        for i in range(args.batch):
            group = next(replay_groups if i % 4 == 0 else novel_groups)
            indices.append(rng.choice(pools[group]))
        rows = [training[i] for i in indices]
        s, h, ac, decoder, target = old.batch(vocab, rows, vectors[indices], device)
        output = model(s, h, ac, decoder)
        loss = F.cross_entropy(output.flatten(0, 1), target.flatten(), ignore_index=0)
        old.b.require(torch.isfinite(loss).item(), 'Non-finite translator loss.')
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        learning['updates'] = step
        if step == 1 or step % interval == 0 or step == args.updates:
            score, counts = score_dev(model, vocab, dev_rows, dev_vectors, device)
            learning['history'].append({'step': step, 'loss': loss.item(), 'macro': score, 'groups': counts})
            print(f'Translator step {step}/{args.updates}. Dev macro {score:.1%}.', flush=True)
            if score > best_score:
                best_score = score
                best = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
                learning['selected_step'] = step
    learning['budget_exhausted'] = learning['updates'] < args.updates
    old.b.require(best is not None, 'No translator checkpoint reached development evaluation.')
    model.load_state_dict(best, strict=True)
    return model.eval().requires_grad_(False)
