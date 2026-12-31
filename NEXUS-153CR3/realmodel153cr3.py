"""NEXUS-153CR3 real-language continuation trainer + safety calibration.

Loads the frozen NEXUS-151 slot model read-only as parent (arithmetic program
grammar), continues training on approved real-language curriculum into a new
isolated checkpoint, and selects a dev-only confidence threshold that keeps
dev accepted precision safe (accepted wrong <= accepted correct) while
maximizing accepted correct answers. No historical weights/thresholds/core
modified.
"""

import copy
from hashlib import sha256

import torch
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import charmodel149fr1 as charbase
import slotmodel151 as slotbase


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def load_parent_slot(path, device):
    ckpt = _torch_load(path)
    char_vocab = list(ckpt['char_vocab'])
    slot_vocab = list(ckpt['program_vocab'])
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(slot_vocab),
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    char_index = {char: index for index, char in enumerate(char_vocab)}
    slot_index = {token: index for index, token in enumerate(slot_vocab)}
    return model, char_vocab, char_index, slot_vocab, slot_index, ckpt


def train_continuation(parent_path, train_rows, dev_rows, device,
                       checkpoint_path, steps=2600, seed=153451, batch=32,
                       eval_every=200, lr=0.0008):
    torch.manual_seed(seed)
    model, char_vocab, char_index, slot_vocab, slot_index, ckpt = (
        load_parent_slot(parent_path, device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=100,
                               metric='dev_exact')
    src, tgt_in, tgt_out = slotbase.encode_slot_batch(
        train_rows, char_index, slot_index)
    dev_src, _dev_tin, dev_tout = slotbase.encode_slot_batch(
        dev_rows, char_index, slot_index)
    dev_targets = [charbase.decode_program_ids(row, slot_vocab)
                   for row in dev_tout.tolist()]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src[idx].to(device), tgt_in[idx].to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=slotbase.PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            exact = slotbase._dev_exact(
                model, dev_src, dev_targets, slot_vocab, device)
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'153CR3 step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    parent_sha = sha256(open(parent_path, 'rb').read()).hexdigest()
    torch.save(dict(
        model=model.state_dict(),
        char_vocab=char_vocab, program_vocab=slot_vocab,
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'],
        training=tracker.summary(steps), seed=seed,
        parent_checkpoint=str(parent_path),
        parent_sha256=parent_sha), checkpoint_path)
    return dict(
        model=model, char_vocab=char_vocab, char_index=char_index,
        slot_vocab=slot_vocab, slot_index=slot_index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path),
        parent_checkpoint=str(parent_path), parent_sha256=parent_sha)


def calibrate_threshold_safe(dev_results):
    """Dev-only threshold: maximize accepted correct with wrong <= correct.

    Unlike 153CR2's 5th-percentile cap (which accepted 125 dev wrong answers)
    and unlike unconstrained F1 maximization (which can prefer low thresholds
    with many false accepts), this policy only considers thresholds whose dev
    accepted precision is at least 50% (tp >= fp), then keeps the one with the
    most accepted correct answers. If no threshold qualifies it abstains on
    everything (threshold > 1.0) instead of accepting unsafe answers.
    """
    candidates = [
        row for row in dev_results
        if row.get('answer') is not None
        and isinstance(row.get('verification'), dict)
        and row['verification'].get('ok') is True
        and row.get('confidence') is not None]
    correct = [row for row in candidates if row.get('answer_correct')]
    wrong = [row for row in candidates if not row.get('answer_correct')]
    actual_pos = len(correct)
    if not candidates:
        return dict(
            threshold=1.000001,
            policy='no_dev_verified_candidates_fallback_abstain_all',
            dev_total=len(dev_results), dev_candidates=0,
            dev_correct_candidates=0, dev_wrong_candidates=0,
            dev_accepted_correct=0, dev_accepted_wrong=0,
            dev_precision=None, dev_recall=None, dev_f1=None,
            dev_correct_coverage=None,
            gold_used_for_calibration=True,
            calibration_scope='curriculum dev selection only')
    thresholds = sorted({float(row['confidence']) for row in candidates})
    best = None
    for threshold in thresholds:
        accepted = [row for row in candidates
                    if float(row['confidence']) >= threshold]
        tp = sum(1 for row in accepted if row.get('answer_correct'))
        fp = len(accepted) - tp
        if tp < 1 or fp > tp:
            continue
        key = (tp, -fp, threshold)
        if best is None or key > best[0]:
            best = (key, threshold, len(accepted), tp, fp)
    if best is None:
        threshold = max(1.000001, max(thresholds) + 1e-6)
        return dict(
            threshold=float(threshold),
            policy=('no_dev_threshold_has_wrong_le_correct; '
                    'fallback_abstain_all'),
            dev_total=len(dev_results),
            dev_candidates=len(candidates),
            dev_correct_candidates=len(correct),
            dev_wrong_candidates=len(wrong),
            dev_accepted_correct=0,
            dev_accepted_wrong=0,
            dev_precision=None,
            dev_recall=0.0,
            dev_f1=0.0,
            dev_correct_coverage=0.0,
            gold_used_for_calibration=True,
            calibration_scope='curriculum dev selection only')
    _key, threshold, answered, tp, fp = best
    precision = tp / answered if answered else 0.0
    recall = tp / actual_pos if actual_pos else 0.0
    f1 = (2 * precision * recall / (precision + recall)
          if (precision + recall) else 0.0)
    return dict(
        threshold=float(threshold),
        policy=('maximize dev accepted correct subject to accepted wrong <= '
                'accepted correct; ties prefer fewer wrong then higher '
                'threshold'),
        dev_total=len(dev_results),
        dev_candidates=len(candidates),
        dev_correct_candidates=len(correct),
        dev_wrong_candidates=len(wrong),
        dev_accepted_correct=tp,
        dev_accepted_wrong=fp,
        dev_precision=precision,
        dev_recall=recall,
        dev_f1=f1,
        dev_correct_coverage=(tp / len(dev_results)
                              if dev_results else None),
        gold_used_for_calibration=True,
        calibration_scope='curriculum dev selection only')


def selfcheck():
    rows = [
        dict(answer=1, verification={'ok': True}, confidence=0.9,
             answer_correct=True),
        dict(answer=2, verification={'ok': True}, confidence=0.8,
             answer_correct=False),
        dict(answer=3, verification={'ok': True}, confidence=0.7,
             answer_correct=True),
        dict(answer=4, verification={'ok': True}, confidence=0.6,
             answer_correct=False),
    ]
    cal = calibrate_threshold_safe(rows)
    bad_rows = [
        dict(answer=1, verification={'ok': True}, confidence=0.9,
             answer_correct=False),
        dict(answer=2, verification={'ok': True}, confidence=0.8,
             answer_correct=False),
    ]
    bad_cal = calibrate_threshold_safe(bad_rows)
    checks = dict(
        selects_safe_threshold=bool(
            abs(cal['threshold'] - 0.7) < 1e-12
            and cal['dev_accepted_correct'] == 2
            and cal['dev_accepted_wrong'] == 1
            and cal['dev_accepted_wrong'] <= cal['dev_accepted_correct']),
        no_candidates_fallback=bool(
            calibrate_threshold_safe([])['threshold'] > 1.0),
        unsafe_fallback_abstains_all=bool(
            bad_cal['threshold'] > 1.0
            and bad_cal['dev_accepted_correct'] == 0
            and bad_cal['dev_accepted_wrong'] == 0
            and 'fallback_abstain_all' in bad_cal['policy']),
    )
    return dict(checks=checks, all_ok=all(checks.values()),
                sample_calibration=cal,
                unsafe_calibration=bad_cal)
