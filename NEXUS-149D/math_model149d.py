"""NEXUS-149D Academy continuation + abstention-aware runtime evaluator.

New versioned module. Loads the frozen NEXUS-149CR3 candidate checkpoint
read-only, expands its vocabulary for the independent paraphrase curriculum,
copies all existing rows/parameters, trains a new isolated checkpoint with
base replay, and evaluates with fail-closed abstention + active diagnosis.
No historical weights are modified; no GSM8K data is used for training.
"""

import copy

import torch
from torch import nn  # noqa: F401
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import math_model149c as base_model
import math_runtime149b as math_rt
import active_abstention149d as active


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def load_parent(path, device):
    ckpt = _torch_load(path)
    vocab = list(ckpt['vocab'])
    model = base_model.MathSeq2Seq(
        len(vocab), dim=ckpt['dim'], heads=ckpt['heads'],
        layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    return model, vocab, ckpt


def extend_vocab(base_vocab, rows):
    known = set(base_vocab)
    extra = set()
    for row in rows:
        extra.update(base_model.tokenize(row['question']))
        extra.update(base_model.program_tokens(row['program']))
    added = sorted(word for word in extra if word not in known)
    return list(base_vocab) + added, added


def build_extended_model(ckpt, new_vocab, seed):
    torch.manual_seed(seed)
    model = base_model.MathSeq2Seq(
        len(new_vocab), dim=ckpt['dim'], heads=ckpt['heads'],
        layers=ckpt['layers'])
    old = ckpt['model']
    old_size = len(ckpt['vocab'])
    state = model.state_dict()
    for key in ('src_embed.weight', 'tgt_embed.weight'):
        state[key][:old_size] = old[key]
    for key in ('out.weight', 'out.bias'):
        state[key][:old_size] = old[key][:old_size]
    for key in list(state):
        if key in ('src_embed.weight', 'tgt_embed.weight',
                   'out.weight', 'out.bias'):
            continue
        state[key] = old[key].clone()
    model.load_state_dict(state)
    return model


def train_academy(parent_path, train_rows, dev_rows, device, checkpoint_path,
                  steps=400, seed=149401, batch=32, eval_every=50, lr=0.001):
    parent_model, base_vocab, ckpt = load_parent(parent_path, device)
    new_vocab, added = extend_vocab(base_vocab, train_rows + dev_rows)
    index = {word: i for i, word in enumerate(new_vocab)}
    model = build_extended_model(ckpt, new_vocab, seed).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = base_model.encode_batch(train_rows, index)
    dev_src, _dev_tin, dev_tout = base_model.encode_batch(dev_rows, index)
    dev_targets = [base_model._decode_row_ids(row, new_vocab)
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
            ignore_index=base_model.PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            preds = model.generate(dev_src.to(device), max_new=20)
            exact = 0
            for pred, target in zip(preds, dev_targets):
                if base_model._decode_row_ids(pred, new_vocab) == target:
                    exact += 1
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'149D step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(), vocab=new_vocab,
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'],
        training=tracker.summary(steps),
        parent_checkpoint=str(parent_path),
        added_vocab=added), checkpoint_path)
    return dict(
        model=model, vocab=new_vocab, index=index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path),
        added_vocab=added,
        parent_parameters=sum(p.numel() for p in parent_model.parameters()),
    )


def predict_one(model, vocab, index, question, device, max_new=20):
    """Fail-closed runtime route: guards -> generate -> parse -> execute."""
    tokens = base_model.tokenize(question)
    oov = sorted(set(token for token in tokens if token not in index))
    result = dict(
        status='abstained', detail=None, oov_tokens=oov,
        predicted_tokens=[], executed=False, answer=None,
    )
    if not tokens:
        result['detail'] = 'missing_input'
        return result
    if oov:
        result['detail'] = f'unseen_vocabulary:{len(oov)} tokens'
        return result
    if not any(token.isdigit() for token in tokens):
        result['detail'] = 'missing_quantities'
        return result

    # Dummy valid program only to satisfy encode_batch; target is ignored at
    # generation time.
    row = dict(question=question, program=dict(op='add', a=0, b=0))
    src, _tgt_in, _tgt_out = base_model.encode_batch([row], index)
    with torch.no_grad():
        preds = model.generate(src.to(device), max_new=max_new)
    predicted = base_model._decode_row_ids(preds[0], vocab)
    result['predicted_tokens'] = predicted
    try:
        program = base_model.parse_program(predicted)
        execution = math_rt.execute(program)
        if execution['executed']:
            result['status'] = 'verified_answer'
            result['executed'] = True
            result['answer'] = execution['answer']
            result['detail'] = execution['issue']
        else:
            result['status'] = 'abstained'
            result['detail'] = execution['issue']
    except Exception as exc:
        result['status'] = 'parse_failure'
        result['detail'] = f'{type(exc).__name__}: {exc}'
    return result


def evaluate_rows(model, vocab, rows, device, max_new=20):
    index = {word: i for i, word in enumerate(vocab)}
    results = []
    for row in rows:
        raw = predict_one(model, vocab, index, row['question'], device,
                          max_new=max_new)
        expected = None
        if row.get('program') is not None:
            expected = math_rt.execute(row['program'])['answer']
        exact = bool(raw['answer'] is not None and expected is not None
                     and str(raw['answer']) == str(expected))
        diagnosis = active.diagnose(dict(
            status=raw['status'], detail=raw['detail'],
            oov_tokens=raw['oov_tokens'],
            predicted_tokens=raw['predicted_tokens'],
            question=row['question'], executed=raw['executed']))
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'),
            status=raw['status'], detail=raw['detail'],
            oov_tokens=raw['oov_tokens'],
            predicted_tokens=raw['predicted_tokens'],
            executed=raw['executed'], answer=raw['answer'],
            expected_answer=expected,
            answer_correct=exact,
            program_exact=bool(
                row.get('program') is not None
                and raw['predicted_tokens']
                == base_model.program_tokens(row['program'])),
            abstention=diagnosis,
        ))
    return results
