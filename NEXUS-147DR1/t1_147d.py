"""NEXUS-147DR1 T1: balanced evaluation + full internet ablation.

Shadow module for NEXUS-147D run (read-only). Fixes:
- balanced classes per split (equal VERIFIED/UNVERIFIED/INVALID) so overall
  accuracy is not dominated by INVALID flags;
- includes real provider response-length features (20-dim vector) for term
  variation;
- no-internet ablation zeroes the whole feature vector (all evidence-derived
  features), not only provider selectors;
- same weighted reliability policy labels as D (preregistered in D).
"""

import torch
from torch import nn

from early_stop147b2 import EarlyStopTracker


PROVIDERS = ('wikipedia', 'wiktionary', 'wikidata', 'datamuse')
WEIGHTS = (1.0, 0.8, 0.5, 0.2)
TRAIN_TERMS = ('penguin', 'paper', 'book')
DEV_TERMS = ('dolphin', 'lamp', 'bridge')
EXAM_TERMS = ('owl', 'desk', 'harbor')
LABELS = ('VERIFIED', 'UNVERIFIED', 'INVALID')
MIN_PER_CLASS = 8


def _provider_ok_mask(records):
    mask = 0
    for index, provider in enumerate(PROVIDERS):
        if (records.get(provider) or {}).get('ok'):
            mask |= 1 << index
    return mask


def _length_features(records):
    out = []
    for provider in PROVIDERS:
        row = records.get(provider) or {}
        length = len(str(row.get('description') or ''))
        out.append(min(1.0, length / 1200.0))
    return out


def _features_and_label(base_ok_mask, lengths, active_mask, hash_bad,
                        conflict, stale, duplicate):
    active = active_mask & base_ok_mask
    active_bits = [1.0 if active >> i & 1 else 0.0 for i in range(4)]
    hash_ok_bits = [1.0 if (active >> i & 1) and not hash_bad else 0.0
                    for i in range(4)]
    valid_mask = active & (~0 if not hash_bad else 0)
    if stale:
        valid_mask = 0
    valid_count = bin(valid_mask).count('1')
    weighted = sum(WEIGHTS[i] for i in range(4) if valid_mask >> i & 1)
    missing_count = 4 - bin(active).count('1')
    if hash_bad or conflict:
        label = 2
    elif stale or duplicate:
        label = 1
    elif weighted >= 1.3 - 1e-9:
        label = 0
    else:
        label = 1
    features = [
        *active_bits,
        *hash_ok_bits,
        1.0 if conflict else 0.0,
        1.0 if stale else 0.0,
        1.0 if duplicate else 0.0,
        1.0 if hash_bad else 0.0,
        missing_count / 4.0,
        valid_count / 4.0,
        bin(active).count('1') / 4.0,
        1.0,
        *lengths,
    ]
    return features, label


def build_examples(records_by_term, terms):
    xs, ys, meta = [], [], []
    for term in terms:
        records = records_by_term[term]
        base_ok = _provider_ok_mask(records)
        lengths = _length_features(records)
        for active in range(16):
            for hash_bad in (0, 1):
                for conflict in (0, 1):
                    for stale in (0, 1):
                        for duplicate in (0, 1):
                            x, y = _features_and_label(
                                base_ok, lengths, active, hash_bad,
                                conflict, stale, duplicate)
                            xs.append(x)
                            ys.append(y)
                            meta.append(dict(
                                term=term, active_mask=active,
                                hash_bad=hash_bad, conflict=conflict,
                                stale=stale, duplicate=duplicate))
    # Deterministic class-balanced selection per split.
    groups = {label: [] for label in range(3)}
    for x, y, m in zip(xs, ys, meta):
        groups[y].append((x, y, m))
    per_class = min(len(rows) for rows in groups.values())
    if per_class < MIN_PER_CLASS:
        raise ValueError(
            f'balanced T1 split too small: {per_class} per class')
    bx, by, bm = [], [], []
    for label in range(3):
        for x, y, m in groups[label][:per_class]:
            bx.append(x)
            by.append(y)
            bm.append(m)
    return (torch.tensor(bx, dtype=torch.float32),
            torch.tensor(by, dtype=torch.long), bm)


def rule_predict(x):
    conflict = float(x[8])
    stale = float(x[9])
    duplicate = float(x[10])
    hash_bad = float(x[11])
    active_count = float(x[14])
    if hash_bad or conflict:
        return 2
    if stale or duplicate:
        return 1
    return 0 if active_count >= 0.5 - 1e-9 else 1


def ablate_provider_features(x):
    """No-internet ablation: remove ALL evidence-derived features."""
    return torch.zeros_like(x)


class EvidenceAdjudicator(nn.Module):
    def __init__(self, input_dim=20, hidden=48):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden), nn.SiLU(),
            nn.Linear(hidden, hidden), nn.SiLU(),
            nn.Linear(hidden, 3))

    def forward(self, x):
        return self.net(x)


def _eval(model, x, y, device):
    model.eval()
    with torch.no_grad():
        logits = model(x.to(device))
        loss = float(nn.functional.cross_entropy(
            logits, y.to(device), reduction='mean'))
        pred = logits.argmax(-1).cpu()
        correct = int((pred == y).sum().item())
    return loss, correct, pred


def train_model(train_x, train_y, dev_x, dev_y, device, checkpoint_path,
                steps=600, seed=147014, eval_every=25, batch=64):
    torch.manual_seed(seed)
    model = EvidenceAdjudicator().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.004)
    generator = torch.Generator().manual_seed(seed)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=25,
                               metric='dev_accuracy')
    logs = []
    for step in range(1, steps + 1):
        model.train()
        indices = torch.randint(len(train_x), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(train_x[indices].to(device))
        loss = nn.functional.cross_entropy(logits, train_y[indices].to(device))
        loss.backward()
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            dev_loss, correct, _ = _eval(model, dev_x, dev_y, device)
            accuracy = correct / len(dev_y)
            state = {k: v.detach().cpu().clone()
                     for k, v in model.state_dict().items()}
            stopped = tracker.observe(step, accuracy, dev_loss, state)
            logs.append(dict(step=step, dev_accuracy=accuracy,
                             dev_loss=dev_loss, stopped=stopped))
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    train_loss, train_correct, _ = _eval(model, train_x, train_y, device)
    dev_loss, dev_correct, _ = _eval(model, dev_x, dev_y, device)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(model=model.state_dict(), input_dim=20, hidden=48,
                    training=tracker.summary(steps)), checkpoint_path)
    return dict(
        model=model, logs=logs, early_stop=tracker.summary(steps),
        train=dict(states=len(train_y),
                   accuracy=train_correct / len(train_y), loss=train_loss),
        dev=dict(states=len(dev_y),
                 accuracy=dev_correct / len(dev_y), loss=dev_loss),
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()))


def evaluate_details(model, x, y, device):
    loss, correct, pred = _eval(model, x, y, device)
    return dict(total=len(y), correct=correct, accuracy=correct / len(y),
                loss=loss, predictions=pred.tolist())
