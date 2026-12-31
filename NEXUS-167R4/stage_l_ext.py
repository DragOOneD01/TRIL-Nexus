"""NEXUS-167R4 Stage-L-only extended capacity/training diagnostic.

Builds on NEXUS-167R3R2 corrected Stage-L evaluation (read-only) and compares:
  bgru128_long   : previous best architecture (hidden128/emb64), 2500 steps
  bgru256_long   : larger capacity (hidden256/emb128), multi-mask objective
  bgru256_single : larger capacity + single-mask objective matching eval
Still strictly Stage L only; no W/P/C code or progression. Mastery threshold
0.40 unchanged; stable all-position eval + statistically grounded rollback.
"""

import copy
import importlib.util
import math
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

_ROOT = Path(__file__).resolve().parent.parent
_base_path = _ROOT / 'NEXUS-167R3R2' / 'stage_l.py'
_spec = importlib.util.spec_from_file_location(
    '_nexus167r3r2_stage_l_base', _base_path)
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

CHAR_MASK = base.CHAR_MASK
build_char_vocab = base.build_char_vocab
encode_words = base.encode_words
encode_variants = base.encode_variants
normalize_word = base.normalize_word
stable_accuracy = base.stable_accuracy
legacy_single_mask_accuracy = base.legacy_single_mask_accuracy
baselines = base.baselines


class MaskedCharGRU(nn.Module):
    def __init__(self, vocab_size, emb_dim=32, hidden=64, layers=1,
                 dropout=0.1):
        super().__init__()
        self.emb_dim = emb_dim
        self.hidden = hidden
        self.layers = layers
        self.embed = nn.Embedding(vocab_size, emb_dim, padding_idx=base.CHAR_PAD)
        self.dropout = nn.Dropout(dropout)
        self.gru = nn.GRU(
            emb_dim, hidden, num_layers=layers, batch_first=True,
            bidirectional=True, dropout=dropout if layers > 1 else 0.0)
        self.out = nn.Linear(2 * hidden, vocab_size)

    def forward(self, ids):
        embedded = self.dropout(self.embed(ids))
        hidden, _state = self.gru(embedded)
        return self.out(hidden)


def _mask_single_batch(words, char_index, generator):
    ids, live = base.encode_words(words, char_index)
    targets = torch.full_like(ids, -100)
    for row in range(ids.size(0)):
        length = int((~live[row]).sum().item())
        if length <= 0:
            continue
        pos = int(torch.randint(length, (1,), generator=generator).item())
        targets[row, pos] = ids[row, pos]
        ids[row, pos] = CHAR_MASK
    return ids, targets, live


def train_arm_ext(arm_name, train_words, heldout_words, objective, hidden,
                  emb_dim, layers, device, checkpoint_path, steps=2500,
                  eval_every=100, seed=167401, batch=64, lr=0.002,
                  weight_decay=0.001, mask_prob=0.25, patience=12,
                  lr_floor=1e-4):
    torch.manual_seed(seed)
    char_vocab, char_index = build_char_vocab()
    model = MaskedCharGRU(
        len(char_vocab), emb_dim=emb_dim, hidden=hidden,
        layers=layers).to(device)
    initial_embed = model.embed.weight.detach().cpu().clone()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    generator = torch.Generator().manual_seed(seed)
    initial_eval = stable_accuracy(model, char_index, heldout_words, device)
    best_accuracy = initial_eval['accuracy']
    best_state = copy.deepcopy(model.state_dict())
    best_optimizer = copy.deepcopy(optimizer.state_dict())
    best_step = 0
    no_improve = 0
    rollback_count = 0
    lr_halvings = 0
    legacy_would_rollback_count = 0
    stopped_early = False
    current_lr = lr
    running_loss = 0.0
    running_count = 0
    logs = [dict(
        step=0, lr=lr, train_loss=0.0,
        val_accuracy=initial_eval['accuracy'],
        val_se=initial_eval['bootstrap_se'],
        ci95_low=initial_eval['ci95_low'], ci95_high=initial_eval['ci95_high'],
        rollback=False, rollback_tolerance=None,
        legacy_would_rollback=False, stopped=False)]
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(
            len(train_words), (batch,), generator=generator).tolist()
        words = [train_words[index] for index in indices]
        if objective == 'masked_positions':
            ids, targets, _live = base._mask_training_batch(
                words, char_index, generator, mask_prob=mask_prob)
        elif objective == 'single_mask_positions':
            ids, targets, _live = _mask_single_batch(
                words, char_index, generator)
        else:
            raise ValueError(f'unknown objective: {objective}')
        logits = model(ids.to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            targets.to(device).reshape(-1), ignore_index=-100)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        running_loss += float(loss.item()) * len(words)
        running_count += len(words)
        if step % eval_every == 0 or step == steps:
            evaluated = stable_accuracy(
                model, char_index, heldout_words, device)
            accuracy = evaluated['accuracy']
            se = evaluated['bootstrap_se'] or 0.0
            tolerance = max(0.02, 2.0 * se)
            legacy_would = bool(accuracy < best_accuracy - 0.01)
            if legacy_would:
                legacy_would_rollback_count += 1
            improved = bool(accuracy > best_accuracy + 1e-9)
            rollback = False
            if improved:
                best_accuracy = accuracy
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                best_optimizer = copy.deepcopy(optimizer.state_dict())
                no_improve = 0
            else:
                no_improve += 1
                if (accuracy < best_accuracy - tolerance
                        and current_lr * 0.5 >= lr_floor):
                    model.load_state_dict(best_state)
                    optimizer.load_state_dict(best_optimizer)
                    current_lr = max(lr_floor, current_lr * 0.5)
                    for group in optimizer.param_groups:
                        group['lr'] = current_lr
                    rollback_count += 1
                    lr_halvings += 1
                    rollback = True
            stop = bool(no_improve >= patience
                        and step >= max(2 * eval_every, 500))
            if stop:
                stopped_early = True
            logs.append(dict(
                step=step, lr=current_lr,
                train_loss=running_loss / max(1, running_count),
                val_accuracy=accuracy, val_se=se,
                ci95_low=evaluated['ci95_low'],
                ci95_high=evaluated['ci95_high'],
                rollback=rollback, rollback_tolerance=tolerance,
                legacy_would_rollback=legacy_would, stopped=stop))
            print(f'167R4 arm={arm_name} step={step} lr={current_lr:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'val_acc={accuracy:.4f} se={se:.4f} '
                  f'rollback={rollback} legacy_would={legacy_would} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    final_stable = stable_accuracy(
        model, char_index, heldout_words, device)
    final_legacy = legacy_single_mask_accuracy(
        model, char_index, heldout_words, device)
    early_stop = dict(
        metric='stable_single_mask_all_positions', best_accuracy=best_accuracy,
        best_step=best_step, configured_steps=steps,
        observed_evaluations=len(logs), stopped_early=stopped_early,
        rollback_count=rollback_count, lr_halvings=lr_halvings,
        legacy_would_rollback_count=legacy_would_rollback_count,
        final_lr=current_lr)
    checkpoint_path = Path(checkpoint_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        version='NEXUS-167R4', arm=arm_name,
        model={key: value.detach().cpu()
               for key, value in model.state_dict().items()},
        char_vocab=char_vocab, emb_dim=emb_dim, hidden=hidden,
        layers=layers, objective=objective, seed=seed, training=early_stop,
        metrics=dict(stable=final_stable, legacy=final_legacy)),
        checkpoint_path)
    return dict(
        arm=arm_name, objective=objective, emb_dim=emb_dim, hidden=hidden,
        layers=layers, logs=logs, early_stop=early_stop,
        final_stable=final_stable, final_legacy=final_legacy,
        parameters=sum(p.numel() for p in model.parameters()),
        embedding_delta_l2=float(
            (model.embed.weight.detach().cpu() - initial_embed).norm().item()),
        checkpoint=str(checkpoint_path))


def selfcheck():
    base_check = base.selfcheck()
    torch.manual_seed(0)
    vocab, index = build_char_vocab()
    model = MaskedCharGRU(len(vocab), emb_dim=4, hidden=8, layers=2)
    ids, live = encode_words(['apple', 'box'], index)
    logits = model(ids)
    generator = torch.Generator().manual_seed(0)
    masked_ids, targets, _live = _mask_single_batch(
        ['apple', 'box'], index, generator)
    demo = stable_accuracy(model, index, ['apple', 'box'], 'cpu',
                           bootstrap=8, seed=0)
    checks = dict(
        base_selfcheck=bool(base_check.get('all_ok')),
        forward_shape=bool(logits.shape == (2, 5, len(vocab))),
        single_mask_exactly_one_target=bool(
            int((targets >= 0).sum().item()) == 2),
        stable_eval_works=bool(demo['accuracy'] is not None),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
