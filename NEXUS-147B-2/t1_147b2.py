"""NEXUS-147B-2 T1: internet-evidence adjudication competence experiment.

Uses real public internet provider records acquired through gateway147b2
(Wikipedia/Wiktionary/Wikidata/Datamuse) as base evidence packs. A transparent
synthetic trust simulation (inspired by NEXUS-012R2/R6 source families) marks
provider subsets/noise/conflict/staleness/duplicates and yields labels
VERIFIED/UNVERIFIED/INVALID. The labels are a declared trust contract, not web
truth. A small neural EvidenceAdjudicator (new parameters, isolated checkpoint)
is trained with a dev-only early-stop utility; exam terms are disjoint and
evaluation uses only saved evidence features (no network during exam).
"""

import copy

import torch
from torch import nn

from early_stop147b2 import EarlyStopTracker


PROVIDERS = ('wikipedia', 'wiktionary', 'wikidata', 'datamuse')
TRAIN_TERMS = ('penguin', 'paper', 'book')
DEV_TERMS = ('dolphin', 'lamp', 'bridge')
EXAM_TERMS = ('owl', 'desk', 'harbor')
LABELS = ('VERIFIED', 'UNVERIFIED', 'INVALID')


class EvidenceAdjudicator(nn.Module):
    def __init__(self, input_dim=16, hidden=48):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, hidden), nn.SiLU(),
            nn.Linear(hidden, hidden), nn.SiLU(),
            nn.Linear(hidden, 3))

    def forward(self, x):
        return self.net(x)


def _provider_ok_mask(records):
    mask = 0
    for index, provider in enumerate(PROVIDERS):
        row = records.get(provider) or {}
        if row.get('ok'):
            mask |= 1 << index
    return mask


def _features_and_label(base_ok_mask, active_mask, hash_bad, conflict,
                        stale, duplicate):
    active = active_mask & base_ok_mask
    active_bits = [1.0 if active >> i & 1 else 0.0 for i in range(4)]
    hash_ok_bits = [1.0 if (active >> i & 1) and not hash_bad else 0.0
                    for i in range(4)]
    verified_mask = active & (~0 if not hash_bad else 0)
    if stale:
        verified_mask = 0
    valid_count = bin(verified_mask & base_ok_mask).count('1')
    missing_count = 4 - bin(active).count('1')
    if hash_bad or conflict:
        label = 2
    elif stale or duplicate:
        label = 1
    elif valid_count >= 2:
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
    ]
    return features, label


def build_examples(records_by_term, terms):
    xs, ys, meta = [], [], []
    for term in terms:
        records = records_by_term[term]
        base_ok = _provider_ok_mask(records)
        for active in range(16):
            for hash_bad in (0, 1):
                for conflict in (0, 1):
                    for stale in (0, 1):
                        for duplicate in (0, 1):
                            x, y = _features_and_label(
                                base_ok, active, hash_bad, conflict,
                                stale, duplicate)
                            xs.append(x)
                            ys.append(y)
                            meta.append(dict(
                                term=term, active_mask=active,
                                hash_bad=hash_bad, conflict=conflict,
                                stale=stale, duplicate=duplicate))
    return (torch.tensor(xs, dtype=torch.float32),
            torch.tensor(ys, dtype=torch.long), meta)


def rule_predict(x):
    conflict = float(x[8])
    stale = float(x[9])
    duplicate = float(x[10])
    hash_bad = float(x[11])
    valid_count = float(x[13])
    if hash_bad or conflict:
        return 2
    if stale or duplicate:
        return 1
    if valid_count >= 0.5 - 1e-9:
        return 0
    return 1


def _loss_and_correct(model, x, y, device):
    model.eval()
    with torch.no_grad():
        logits = model(x.to(device))
        loss = float(nn.functional.cross_entropy(
            logits, y.to(device), reduction='mean'))
        pred = logits.argmax(-1).cpu()
        correct = int((pred == y).sum().item())
    return loss, correct, pred


def train_model(train_x, train_y, dev_x, dev_y, device, checkpoint_path,
                steps=600, seed=147002, eval_every=25, batch=64):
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
            dev_loss, correct, _ = _loss_and_correct(
                model, dev_x, dev_y, device)
            accuracy = correct / len(dev_y)
            state = {k: v.detach().cpu().clone()
                     for k, v in model.state_dict().items()}
            stopped = tracker.observe(step, accuracy, dev_loss, state)
            logs.append(dict(step=step, dev_accuracy=accuracy,
                             dev_loss=dev_loss, stopped=stopped))
            print(f'T1 step={step} dev_acc={accuracy:.4f} '
                  f'dev_loss={dev_loss:.6f} stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    train_loss, train_correct, _ = _loss_and_correct(
        model, train_x, train_y, device)
    dev_loss, dev_correct, _ = _loss_and_correct(model, dev_x, dev_y, device)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(), features=16, hidden=48,
        labels=list(LABELS), training=tracker.summary(steps)),
        checkpoint_path)
    return dict(
        model=model,
        logs=logs,
        early_stop=tracker.summary(steps),
        train=dict(states=len(train_y),
                   accuracy=train_correct / len(train_y),
                   loss=train_loss),
        dev=dict(states=len(dev_y), accuracy=dev_correct / len(dev_y),
                 loss=dev_loss),
        checkpoint=str(checkpoint_path),
        parameters=sum(p.numel() for p in model.parameters()),
    )


def evaluate_model(model, x, y, device):
    loss, correct, pred = _loss_and_correct(model, x, y, device)
    labels = y.cpu().tolist()
    predicted = pred.tolist()
    per_class = {}
    for index, name in enumerate(LABELS):
        total = sum(1 for label in labels if label == index)
        hit = sum(1 for label, guess in zip(labels, predicted)
                  if label == index and guess == index)
        per_class[name] = dict(total=total, correct=hit,
                               accuracy=(hit / total if total else 0.0))
    false_accept = sum(1 for label, guess in zip(labels, predicted)
                       if guess == 0 and label != 0)
    false_reject = sum(1 for label, guess in zip(labels, predicted)
                       if label == 0 and guess != 0)
    rule = [rule_predict(row) for row in x.cpu().tolist()]
    rule_correct = sum(1 for label, guess in zip(labels, rule)
                       if label == guess)
    return dict(
        states=len(labels), accuracy=correct / len(labels), loss=loss,
        per_class=per_class, false_accept=false_accept,
        false_reject=false_reject,
        rule_accuracy=rule_correct / len(labels))
