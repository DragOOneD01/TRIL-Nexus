"""NEXUS-155A token-level transformer trainer and slot-program runtime.

Trains a fresh isolated char-level Transformer encoder-decoder class
(CharMathSeq2Seq) over the hybrid tokenizer155a token vocabulary, with classic
seq2seq training recipe: AdamW + warmup/cosine decay, weight decay, label
smoothing, dropout, gradient clipping, dev-only early plateau stop and best
checkpoint restore. Runtime evaluates tokenized questions through the frozen
151 transparent quantity extractor, slot verification, stepwise planner/native
agreement and active abstention. No historical checkpoint is modified.
"""

import copy
import math

import torch
from torch.nn import functional as F

import charmodel149fr1 as charbase
import charmodel150 as beam_search
import quantities151 as q151
import slot_runtime151 as slot_runtime
import slotmodel151 as slotbase
import verification149f as verify
import active_abstention149d as active_d
import tokenizer155a as tokmod
from fractions import Fraction

PAD, BOS, EOS, UNK = charbase.PAD, charbase.BOS, charbase.EOS, charbase.UNK


def _numeric_equal(answer, expected):
    if answer is None or expected is None:
        return False
    try:
        return Fraction(str(expected).strip().replace(',', '')) == Fraction(
            str(answer).strip())
    except Exception:
        return str(answer).strip() == str(expected).strip()


def encode_batch(rows, token_index, slot_index, max_src=160, max_tgt=24):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src.append(tokmod.encode_tokens(
            row['question'], token_index, max_src=max_src))
        target_tokens = q151.slot_program_tokens(row['slot_program'])
        out_tokens = [slot_index.get(token, UNK)
                      for token in target_tokens][:max_tgt - 1]
        tgt_in.append([BOS] + out_tokens)
        tgt_out.append(out_tokens + [EOS])

    def pad(sequences, value):
        width = max(1, max(len(seq) for seq in sequences))
        out = torch.full((len(sequences), width), value, dtype=torch.long)
        for index, seq in enumerate(sequences):
            out[index, :len(seq)] = torch.tensor(seq, dtype=torch.long)
        return out

    return pad(src, PAD), pad(tgt_in, PAD), pad(tgt_out, PAD)


def _dev_loss(model, dev_src, dev_tin, dev_tout, device, batch_size=64):
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, dev_src.size(0), batch_size):
            src = dev_src[start:start + batch_size].to(device)
            tin = dev_tin[start:start + batch_size].to(device)
            tout = dev_tout[start:start + batch_size].to(device)
            logits = model(src, tin)
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                tout.reshape(-1), ignore_index=PAD)
            total += float(loss.item()) * src.size(0)
            count += src.size(0)
    return total / max(1, count)


def train_model(train_rows, dev_rows, token_index, slot_vocab, slot_index,
                device, checkpoint_path, steps=6000, seed=155151, batch=32,
                eval_every=250, lr=0.0008, warmup=300, min_lr=1e-5,
                weight_decay=0.01, label_smoothing=0.05, patience_evals=6,
                min_steps=500, dim=192, heads=4, layers=3, ff=512,
                dropout=0.2):
    torch.manual_seed(seed)
    model = charbase.CharMathSeq2Seq(
        len(token_index), len(slot_vocab), dim=dim, heads=heads,
        layers=layers, ff=ff, dropout=dropout, max_len=256).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=weight_decay)
    min_lr_ratio = min_lr / max(lr, 1e-12)

    def lr_factor(step):
        if step <= warmup:
            return max(1e-3, step / float(max(1, warmup)))
        progress = (step - warmup) / float(max(1, steps - warmup))
        progress = min(1.0, max(0.0, progress))
        cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
        return min_lr_ratio + (1.0 - min_lr_ratio) * cosine

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_factor)
    src, tgt_in, tgt_out = encode_batch(
        train_rows, token_index, slot_index)
    dev_src, dev_tin, dev_tout = encode_batch(
        dev_rows, token_index, slot_index)
    dev_targets = [charbase.decode_program_ids(row, slot_vocab)
                   for row in dev_tout.tolist()]
    logs = []
    generator = torch.Generator().manual_seed(seed)
    running_loss = 0.0
    running_count = 0
    best_score = None
    best_loss = None
    best_step = None
    best_state = None
    no_improve = 0
    stopped_early = False
    stop_step = None
    stop_reason = None
    for step in range(1, steps + 1):
        model.train()
        idx = torch.randint(len(train_rows), (batch,), generator=generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(src[idx].to(device), tgt_in[idx].to(device))
        loss = F.cross_entropy(
            logits.reshape(-1, logits.size(-1)),
            tgt_out[idx].to(device).reshape(-1),
            ignore_index=PAD, label_smoothing=label_smoothing)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()
        running_loss += float(loss.item()) * len(idx)
        running_count += len(idx)
        if step % eval_every == 0 or step == steps:
            exact = slotbase._dev_exact(
                model, dev_src, dev_targets, slot_vocab, device)
            score = exact / len(dev_targets)
            dev_loss = _dev_loss(model, dev_src, dev_tin, dev_tout, device)
            improved = (
                best_score is None
                or score > best_score + 1e-9
                or (abs(score - best_score) <= 1e-9
                    and dev_loss < best_loss - 1e-9))
            if improved:
                best_score = score
                best_loss = dev_loss
                best_step = step
                best_state = copy.deepcopy(model.state_dict())
                no_improve = 0
            else:
                no_improve += 1
            stop = bool(step >= min_steps
                        and no_improve >= patience_evals)
            if stop and stop_step is None:
                stop_step = step
                stopped_early = True
                stop_reason = (
                    f'dev_exact no improvement for {no_improve} evals')
            logs.append(dict(
                step=step, lr=optimizer.param_groups[0]['lr'],
                train_loss=running_loss / max(1, running_count),
                dev_exact=score, dev_loss=dev_loss, stopped=stop))
            print(f'155A step={step} lr={optimizer.param_groups[0]["lr"]:.6f} '
                  f'train_loss={running_loss / max(1, running_count):.4f} '
                  f'dev_exact={score:.4f} dev_loss={dev_loss:.4f} '
                  f'stopped={stop}', flush=True)
            running_loss = 0.0
            running_count = 0
            if stop:
                break
    model.load_state_dict(best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    early_stop = dict(
        metric='dev_exact', target_score=1.0, patience=patience_evals,
        min_steps=min_steps, configured_steps=steps,
        observed_evaluations=len(logs), best_step=best_step,
        best_score=best_score, best_loss=best_loss,
        stopped_early=stopped_early, stop_step=stop_step,
        stop_reason=stop_reason,
        steps_saved=(steps - stop_step if stop_step is not None else 0))
    torch.save(dict(
        model=model.state_dict(), token_vocab=token_vocab_from_index(
            token_index), program_vocab=slot_vocab,
        dim=dim, heads=heads, layers=layers, ff=ff, dropout=dropout,
        max_len=256, training=early_stop, seed=seed), checkpoint_path)
    return dict(
        model=model, token_index=token_index, slot_vocab=slot_vocab,
        slot_index=slot_index, logs=logs, early_stop=early_stop,
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def token_vocab_from_index(token_index):
    return [token for token, _ in sorted(
        token_index.items(), key=lambda item: item[1])]


def evaluate_rows_token(model, token_index, slot_vocab,
                        rows, device, covered, confidence_threshold=0.0,
                        beam_width=3, max_new=20, max_src=160):
    results = []
    for row in rows:
        question = row['question']
        quantities = q151.extract_quantities(question)
        conflicts = verify.detect_conflict(question)
        expected = row.get('expected_answer')
        if not quantities or conflicts:
            if conflicts:
                detail = 'conflict_detected:' + ';'.join(conflicts)
                diagnosis = verify.diagnose_verification_failure(conflicts)
                verification = dict(ok=False, issues=list(conflicts),
                                    stage='pre_generation_guard')
            elif not quantities:
                detail = 'missing_quantities'
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
                verification = dict(ok=False, issues=[],
                                    stage='pre_generation_guard')
            else:
                detail = 'missing_input'
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
                verification = dict(ok=False, issues=[],
                                    stage='pre_generation_guard')
            results.append(dict(
                question_sha256=row.get('question_sha256'),
                skill=row.get('skill'), status='abstained', detail=detail,
                predicted_tokens=[], executed=False, answer=None,
                candidate_answer=None, expected_answer=expected,
                answer_correct=False, candidate_answer_correct=False,
                program_exact=False, confidence=None,
                extracted_quantities=[str(v) for v in quantities],
                used_quantities=[], unused_quantities=[],
                verification=verification,
                planner=dict(steps=0, operation_steps=0, recovered=False,
                             attempts=[], trace=[]),
                abstention=diagnosis))
            continue
        src_ids = tokmod.encode_tokens(
            question, token_index, max_src=max_src)
        candidates = beam_search.generate_candidates(
            model, src_ids, device, slot_vocab,
            beam_width=beam_width, max_new=max_new)
        top_confidence = (candidates[0]['confidence']
                          if candidates else None)
        top_tokens = (candidates[0]['tokens'] if candidates else [])
        outcome = slot_runtime.recover_and_execute(
            quantities, candidates, covered)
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
            diagnosis = slotbase._none_diagnosis()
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
                attempts=outcome['attempts'], trace=accepted['trace'])
            used_quantities = (verification or {}).get(
                'used_quantities', [])
            unused_quantities = (verification or {}).get(
                'unused_quantities', [])
        else:
            if low_confidence:
                tokens = top_tokens
                threshold_candidate_conf = max(
                    [float(attempt.get('confidence') or 0.0)
                     for attempt in outcome.get('attempts', [])
                     if attempt.get('ok')] or [float(top_confidence or 0.0)])
                conf = threshold_candidate_conf
                detail = (f'low_program_confidence:{conf:.6f}'
                          f'<{confidence_threshold:.6f}')
                status = 'abstained'
                executed = False
                answer = None
                attempts = outcome.get('attempts') or []
                tokens = (attempts[-1].get('tokens') if attempts else []) \
                    or top_tokens
                verification = dict(
                    ok=True, issues=[],
                    stage='verification_before_confidence')
                diagnosis = verify.diagnose_low_confidence(
                    conf, confidence_threshold)
                planner_info = dict(
                    steps=0, operation_steps=0, recovered=False,
                    attempts=attempts, trace=[])
                used_quantities = []
                unused_quantities = []
            else:
                conf = top_confidence
                tokens = top_tokens
                status = 'abstained'
                executed = False
                answer = None
                attempts = outcome.get('attempts') or []
                if not attempts:
                    detail = 'no_candidate_program'
                    issues = ['recovery_exhausted']
                else:
                    last = attempts[-1]
                    issues = list(last.get('issues') or [])
                    detail = (f'{last.get("stage")}_failed:'
                              + ';'.join(issues))
                verification = (outcome.get('first_verification')
                                or dict(ok=False, issues=list(issues),
                                        stage='candidate_rejected'))
                diagnosis = slot_runtime.diagnose_slot_failure(issues)
                planner_info = dict(
                    steps=int((attempts[-1].get('steps')
                               if attempts else 0) or 0),
                    operation_steps=0, recovered=False,
                    attempts=attempts, trace=[])
                used_quantities = []
                unused_quantities = []
        cand_answer = outcome.get('first_candidate_answer')
        exact = _numeric_equal(answer, expected)
        candidate_exact = _numeric_equal(cand_answer, expected)
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'), status=status, detail=detail,
            predicted_tokens=tokens, executed=executed, answer=answer,
            candidate_answer=cand_answer, expected_answer=expected,
            answer_correct=exact, candidate_answer_correct=candidate_exact,
            program_exact=bool(
                row.get('slot_tokens') is not None
                and tokens == row.get('slot_tokens')),
            confidence=conf,
            extracted_quantities=[str(v) for v in quantities],
            used_quantities=used_quantities,
            unused_quantities=unused_quantities,
            verification=verification,
            planner=planner_info,
            abstention=diagnosis))
    return results


def summarize_results(rows, base_results, threshold):
    out_rows = []
    correct = wrong = active = low_conf = 0
    status_counts = {}
    per_skill = {}
    raw_top_executable = 0
    raw_top_correct = 0
    raw_program_exact = 0
    for row, result in zip(rows, base_results):
        if result.get('candidate_answer') is not None:
            raw_top_executable += 1
        if _numeric_equal(result.get('candidate_answer'),
                          row.get('expected_answer')):
            raw_top_correct += 1
        if (row.get('slot_tokens') is not None
                and result.get('predicted_tokens') == row.get('slot_tokens')):
            raw_program_exact += 1
        status = result.get('status')
        detail = result.get('detail')
        confidence = result.get('confidence')
        answer = result.get('answer')
        exact = False
        if status == 'verified_answer' and answer is not None:
            if confidence is None or float(confidence) < float(threshold):
                status = 'abstained'
                low_conf += 1
                detail = (f'low_program_confidence:'
                          f'{float(confidence or 0.0):.6f}<{float(threshold):.6f}')
                answer_out = None
            else:
                answer_out = answer
                exact = _numeric_equal(answer_out, row.get('expected_answer'))
        else:
            status = 'abstained'
            answer_out = None
        if status == 'verified_answer':
            if exact:
                correct += 1
            else:
                wrong += 1
        else:
            active += 1
        status_counts[status] = status_counts.get(status, 0) + 1
        skill = row.get('skill') or 'unknown'
        bucket = per_skill.setdefault(
            skill, dict(total=0, correct=0, wrong=0, abstained=0))
        bucket['total'] += 1
        if status == 'verified_answer' and exact:
            bucket['correct'] += 1
        elif status == 'verified_answer':
            bucket['wrong'] += 1
        else:
            bucket['abstained'] += 1
        out_rows.append(dict(
            id=row.get('id'), question_sha256=row.get('question_sha256'),
            skill=skill, status=status, detail=detail,
            predicted_tokens=result.get('predicted_tokens'),
            answer=answer_out, evaluator_gold=row.get('expected_answer'),
            exact_match=exact, confidence=confidence,
            verification=result.get('verification'),
            planner_retries=len((result.get('planner') or {}).get(
                'attempts', []))))
    total = len(rows)
    return dict(
        rows=out_rows,
        metrics=dict(
            total=total, correct=correct, wrong=wrong,
            active_abstentions=active, passive_abstentions=0,
            low_confidence_abstentions=low_conf,
            exact_accuracy=(correct / total if total else None),
            answered=correct + wrong,
            answered_accuracy=(correct / (correct + wrong)
                               if (correct + wrong) else None),
            threshold=float(threshold), status_counts=status_counts,
            raw_top_executable=raw_top_executable,
            raw_top_correct=raw_top_correct,
            raw_top_accuracy=(raw_top_correct / total if total else None),
            raw_program_exact=raw_program_exact,
            raw_program_exact_rate=(raw_program_exact / total
                                    if total else None),
            per_skill=per_skill))


def selfcheck():
    vocab = ['<pad>', '<start>', '<end>', '<unk>', '<num>']
    token_index = {token: i for i, token in enumerate(vocab)}
    rows = [dict(
        question='Milo has 5 pencils and receives 3 more. How many?',
        slot_program=dict(op='add', a=0, b=1), skill='add',
        question_sha256='x', slot_tokens=['add', 'q0', 'q1'])]
    slot_vocab, slot_index = q151.build_slot_vocab()
    src, tin, tout = encode_batch(rows, token_index, slot_index)
    checks = dict(
        batch_shapes=bool(src.dim() == 2 and tin.dim() == 2
                          and tout.dim() == 2
                          and src.size(0) == 1),
        target_has_bos_eos=bool(tin[0, 0].item() == BOS
                                and EOS in tout[0].tolist()),
        slot_vocab_roundtrip=bool(
            charbase.decode_program_ids(
                [slot_index[t] for t in ['add', 'q0', 'q1']] + [EOS],
                slot_vocab) == ['add', 'q0', 'q1']),
        numeric_equal=bool(_numeric_equal('37/2', '18.5')),
    )
    return dict(checks=checks, all_ok=all(checks.values()))
