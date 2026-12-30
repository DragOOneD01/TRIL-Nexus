"""NEXUS-150 character-model continuation + beam/planner runtime.

New versioned module. Loads the frozen NEXUS-149FR1 char checkpoint read-only,
continues training on independent multi-step chain examples plus base/
paraphrase/composition/lexical replay into a new isolated checkpoint, and
runs runtime with: guards -> beam candidates -> transparent verification ->
stepwise working-memory planner with rollback/recovery -> calibrated
confidence threshold. Rejected candidates/rollbacks are observable and never
become answers unless verified and above threshold.
"""

import copy
import re

import torch
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import charmodel149fr1 as charbase
import math_model149c as base_model
import math_runtime149b as math_rt
import active_abstention149d as active_d
import verification149f as verify
import planner150 as planner

PAD, BOS, EOS, UNK = 0, 1, 2, 3


def _torch_load(path):
    try:
        return torch.load(path, map_location='cpu', weights_only=False)
    except TypeError:
        return torch.load(path, map_location='cpu')


def load_parent_char(path, device):
    ckpt = _torch_load(path)
    char_vocab = list(ckpt['char_vocab'])
    program_vocab = list(ckpt['program_vocab'])
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(program_vocab),
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'])
    model.load_state_dict(ckpt['model'])
    model.to(device)
    model.eval()
    char_index = {char: index for index, char in enumerate(char_vocab)}
    program_index = {token: index for index, token in enumerate(program_vocab)}
    return model, char_vocab, char_index, program_vocab, program_index, ckpt


def train_continuation(parent_path, train_rows, dev_rows, device,
                       checkpoint_path, steps=800, seed=150151, batch=32,
                       eval_every=100, lr=0.001):
    model, char_vocab, char_index, program_vocab, program_index, ckpt = (
        load_parent_char(parent_path, device))
    # Fail closed if the new curriculum needs characters/program tokens not
    # present in the frozen parent vocabularies.
    for row in train_rows + dev_rows:
        missing_chars = sorted(
            {char for char in charbase.char_tokenize(row['question'])
             if char not in char_index})
        if missing_chars:
            raise RuntimeError(f'char vocab missing chars: {missing_chars[:5]}')
        missing_tokens = sorted(
            {token for token in base_model.program_tokens(row['program'])
             if token not in program_index})
        if missing_tokens:
            raise RuntimeError(
                f'program vocab missing tokens: {missing_tokens[:5]}')
    torch.manual_seed(seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = charbase.encode_batch(
        train_rows, char_index, program_index)
    dev_src, _dev_tin, dev_tout = charbase.encode_batch(
        dev_rows, char_index, program_index)
    dev_targets = [charbase.decode_program_ids(row, program_vocab)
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
            ignore_index=PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            exact = charbase._dev_exact(
                model, dev_src, dev_targets, program_vocab, device)
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'150 step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(),
        char_vocab=char_vocab, program_vocab=program_vocab,
        dim=ckpt['dim'], heads=ckpt['heads'], layers=ckpt['layers'],
        training=tracker.summary(steps),
        parent_checkpoint=str(parent_path),
        seed=seed), checkpoint_path)
    return dict(
        model=model, char_vocab=char_vocab, char_index=char_index,
        program_vocab=program_vocab, program_index=program_index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


@torch.no_grad()
def generate_candidates(model, src_ids, device, program_vocab,
                        beam_width=3, max_new=20):
    model.eval()
    src = torch.tensor([src_ids], dtype=torch.long, device=device)
    src_mask = src.eq(PAD)
    memory = model.encoder(
        model._embed(src, model.src_embed),
        src_key_padding_mask=src_mask)
    active = [([BOS], 0.0, 0, False)]  # seq, logp, count, finished
    finished = []
    for _ in range(max_new):
        next_active = []
        for seq, logp, count, _done in active:
            tgt = torch.tensor([seq], dtype=torch.long, device=device)
            length = tgt.size(1)
            causal = torch.triu(
                torch.ones(length, length, device=device,
                           dtype=torch.bool), diagonal=1)
            decoded = model.decoder(
                model._embed(tgt, model.tgt_embed), memory,
                tgt_mask=causal, memory_key_padding_mask=src_mask)
            logits = model.out(decoded[:, -1])[0]
            log_probs = torch.log_softmax(logits, dim=-1)
            k = min(beam_width, log_probs.numel())
            top = torch.topk(log_probs, k)
            for value, index in zip(top.values.tolist(),
                                    top.indices.tolist()):
                new_seq = seq + [int(index)]
                new_logp = logp + float(value)
                new_count = count + 1
                if int(index) == EOS:
                    finished.append((new_seq, new_logp, new_count, True))
                else:
                    next_active.append(
                        (new_seq, new_logp, new_count, False))
        if next_active:
            next_active.sort(key=lambda item: item[1], reverse=True)
            active = next_active[:beam_width]
        else:
            active = []
        if not active:
            break
    all_candidates = finished + active
    results = []
    seen = set()
    for seq, logp, count, _done in all_candidates:
        ids = seq[1:]
        tokens = tuple(charbase.decode_program_ids(ids, program_vocab))
        if tokens in seen:
            continue
        seen.add(tokens)
        mean_logp = logp / max(1, count)
        results.append(dict(
            tokens=list(tokens),
            confidence=float(torch.exp(torch.tensor(mean_logp)).item()),
            mean_logprob=mean_logp))
    results.sort(key=lambda item: item['confidence'], reverse=True)
    return results[:max(1, beam_width * 2)]


def _diagnose_from_outcome(question, outcome, low_confidence=False,
                           threshold=0.0, confidence=0.0):
    if low_confidence:
        return verify.diagnose_low_confidence(confidence, threshold)
    issues = []
    last_stage = None
    if outcome.get('attempts'):
        last = outcome['attempts'][-1]
        issues = list(last.get('issues') or [])
        last_stage = last.get('stage')
    verification = outcome.get('first_verification')
    if last_stage == 'verification' or (
            verification is not None and verification.get('ok') is False):
        if issues:
            return verify.diagnose_verification_failure(issues)
    if issues:
        return planner.diagnose_planner_failure(issues)
    return planner.diagnose_planner_failure(['recovery_exhausted'])


def evaluate_rows(model, char_vocab, char_index, program_vocab,
                  program_index, rows, device, covered,
                  confidence_threshold, beam_width=3, max_new=20):
    results = []
    for row in rows:
        question = row['question']
        text = charbase.normalize_text(question)
        chars = list(text)
        numbers = verify.numeric_tokens(question)
        conflicts = verify.detect_conflict(question)
        expected = None
        if row.get('program') is not None:
            expected = math_rt.execute(row['program'])['answer']

        if not chars or conflicts or not numbers:
            if not chars:
                detail = 'missing_input'
                issues = []
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
            elif conflicts:
                detail = 'conflict_detected:' + ';'.join(conflicts)
                issues = conflicts
                diagnosis = verify.diagnose_verification_failure(conflicts)
            else:
                detail = 'missing_quantities'
                issues = []
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
            results.append(dict(
                question_sha256=row.get('question_sha256'),
                skill=row.get('skill'), wording_variant=row.get(
                    'wording_variant'),
                status='abstained', detail=detail,
                predicted_tokens=[], executed=False, answer=None,
                candidate_answer=None, expected_answer=expected,
                answer_correct=False, candidate_answer_correct=False,
                program_exact=False, confidence=None,
                verification=dict(ok=False, issues=issues,
                                  stage='pre_generation_guard'),
                planner=dict(steps=0, operation_steps=0, recovered=False,
                             attempts=[], trace=[]),
                abstention=diagnosis))
            continue

        src_ids = [char_index.get(char, 1) for char in chars[:192]]
        candidates = generate_candidates(
            model, src_ids, device, program_vocab,
            beam_width=beam_width, max_new=max_new)
        top_confidence = (candidates[0]['confidence']
                          if candidates else None)
        top_tokens = (candidates[0]['tokens'] if candidates else [])
        outcome = planner.recover_and_execute(
            question, candidates, covered)
        low_confidence = False
        accepted = outcome.get('accepted') if outcome.get('ok') else None
        if accepted is not None:
            confidence = float(accepted.get('confidence') or 0.0)
            if confidence < confidence_threshold:
                low_confidence = True
                accepted = None

        if accepted is not None:
            tokens = accepted['tokens']
            answer = accepted['answer']
            verification = accepted.get('verification')
            diagnosis = dict(
                schema_version=verify.SCHEMA_VERSION,
                abstention_kind='none',
                failure_cues=[], missing_competencies=[],
                evidence_need=[], academy_target=None,
                provenance=dict(schema_version=verify.SCHEMA_VERSION,
                                uses_gold_labels=False,
                                cue_sources=['native_execution_succeeded']))
            status = 'verified_answer'
            detail = None
            conf = float(accepted.get('confidence') or 0.0)
            executed = True
            planner_info = dict(
                steps=accepted['steps'],
                operation_steps=sum(
                    1 for step in accepted['trace']
                    if step.get('op') not in ('const',)),
                recovered=bool(outcome['recovered']),
                attempts=outcome['attempts'],
                trace=accepted['trace'])
        else:
            if low_confidence:
                conf = top_confidence
                tokens = top_tokens
                # Find confidence of the candidate that passed verification
                # but failed threshold: use top candidate confidence report.
                threshold_candidate_conf = max(
                    [float(att.get('confidence') or 0.0)
                     for att in outcome.get('attempts', [])
                     if att.get('ok')] or [float(top_confidence or 0.0)])
                conf = threshold_candidate_conf
                detail = (f'low_program_confidence:{conf:.6f}'
                          f'<{confidence_threshold:.6f}')
                status = 'abstained'
                executed = False
                answer = None
                attempts = outcome.get('attempts') or []
                last_tokens = (attempts[-1].get('tokens')
                               if attempts else top_tokens)
                tokens = last_tokens or top_tokens
                verification = dict(ok=True, issues=[],
                                    stage='verification_before_confidence')
                diagnosis = verify.diagnose_low_confidence(
                    conf, confidence_threshold)
                planner_info = dict(
                    steps=0, operation_steps=0, recovered=False,
                    attempts=attempts, trace=[])
            else:
                conf = top_confidence
                tokens = top_tokens
                status = 'abstained'
                executed = False
                answer = None
                if not outcome.get('attempts'):
                    detail = 'no_candidate_program'
                else:
                    last = outcome['attempts'][-1]
                    detail = (f'{last.get("stage")}_failed:'
                              + ';'.join(last.get('issues') or []))
                verification = (outcome.get('first_verification')
                                or dict(ok=False, issues=[],
                                        stage='candidate_rejected'))
                diagnosis = _diagnose_from_outcome(
                    question, outcome, False, confidence_threshold,
                    float(top_confidence or 0.0))
                planner_info = dict(
                    steps=int((outcome.get('attempts') or [{}])[-1].get(
                        'steps') or 0),
                    operation_steps=0,
                    recovered=False,
                    attempts=outcome.get('attempts') or [],
                    trace=[])

        exact = bool(answer is not None and expected is not None
                     and str(answer) == str(expected))
        cand_answer = (outcome.get('first_candidate_answer')
                       if outcome.get('first_candidate_answer') is not None
                       else None)
        candidate_exact = bool(
            cand_answer is not None and expected is not None
            and str(cand_answer) == str(expected))
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'),
            wording_variant=row.get('wording_variant'),
            status=status, detail=detail,
            predicted_tokens=tokens, executed=executed, answer=answer,
            candidate_answer=cand_answer,
            expected_answer=expected,
            answer_correct=exact,
            candidate_answer_correct=candidate_exact,
            program_exact=bool(
                row.get('program') is not None
                and tokens == base_model.program_tokens(row['program'])),
            confidence=conf,
            verification=verification,
            planner=planner_info,
            abstention=diagnosis))
    return results
