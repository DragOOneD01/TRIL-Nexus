"""NEXUS-151 isolated character-encoder / slot-program-decoder model.

New model trained from scratch on the independent slot-program curriculum
(converted base/paraphrase/composition/lexical/chain + broad natural-language
synth examples). Runtime extracts quantities transparently, generates beam
slot-program candidates, verifies slot references/structure/invariants,
executes stepwise with rollback/native agreement/recovery, and applies the
calibrated confidence threshold. No historical checkpoint is modified.
"""

import copy

import torch
from torch.nn import functional as F

from early_stop147b2 import EarlyStopTracker
import charmodel149fr1 as charbase
import charmodel150 as beam_search
import math_runtime149b as math_rt
import active_abstention149d as active_d
import verification149f as verify
import quantities151 as q151
import slot_runtime151 as slot_runtime

PAD, BOS, EOS, UNK = 0, 1, 2, 3


def encode_slot_batch(rows, char_index, slot_index, max_src=240, max_tgt=24):
    src, tgt_in, tgt_out = [], [], []
    for row in rows:
        src.append(charbase.encode_question(row['question'], char_index,
                                            max_src))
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


def _dev_exact(model, dev_src, dev_targets, slot_vocab, device,
               batch_size=64):
    predictions = []
    for start in range(0, dev_src.size(0), batch_size):
        chunk = dev_src[start:start + batch_size].to(device)
        ids = model.generate(chunk, max_new=20)
        predictions.extend(ids)
    exact = 0
    for ids, target in zip(predictions, dev_targets):
        if charbase.decode_program_ids(ids, slot_vocab) == target:
            exact += 1
    return exact


def train_slot_model(train_rows, dev_rows, device, checkpoint_path,
                     steps=1400, seed=151151, batch=32, eval_every=100,
                     lr=0.0015):
    torch.manual_seed(seed)
    char_vocab, char_index = charbase.build_char_vocab()
    slot_vocab, slot_index = q151.build_slot_vocab()
    model = charbase.CharMathSeq2Seq(
        len(char_vocab), len(slot_vocab)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    tracker = EarlyStopTracker(target_score=1.0, patience=2, min_steps=50,
                               metric='dev_exact')
    src, tgt_in, tgt_out = encode_slot_batch(
        train_rows, char_index, slot_index)
    dev_src, _dev_tin, dev_tout = encode_slot_batch(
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
            ignore_index=PAD)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step % eval_every == 0 or step == steps:
            exact = _dev_exact(model, dev_src, dev_targets, slot_vocab,
                               device)
            score = exact / len(dev_targets)
            state = copy.deepcopy(model.state_dict())
            stopped = tracker.observe(step, score, 1.0 - score, state)
            logs.append(dict(step=step, dev_exact=score,
                             dev_loss=1.0 - score, stopped=stopped))
            print(f'151 step={step} dev_exact={score:.4f} '
                  f'stopped={stopped}', flush=True)
            if stopped:
                break
    model.load_state_dict(tracker.best_state)
    model.eval()
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(dict(
        model=model.state_dict(),
        char_vocab=char_vocab, program_vocab=slot_vocab,
        dim=128, heads=4, layers=2,
        training=tracker.summary(steps), seed=seed), checkpoint_path)
    return dict(
        model=model, char_vocab=char_vocab, char_index=char_index,
        slot_vocab=slot_vocab, slot_index=slot_index,
        logs=logs, early_stop=tracker.summary(steps),
        parameters=sum(p.numel() for p in model.parameters()),
        checkpoint=str(checkpoint_path))


def _none_diagnosis():
    return dict(
        schema_version=slot_runtime.SCHEMA_VERSION,
        abstention_kind='none',
        failure_cues=[], missing_competencies=[], evidence_need=[],
        academy_target=None,
        provenance=dict(schema_version=slot_runtime.SCHEMA_VERSION,
                        uses_gold_labels=False,
                        cue_sources=['native_execution_succeeded']))


def evaluate_rows_slot(model, char_vocab, char_index, slot_vocab,
                       slot_index, rows, device, covered,
                       confidence_threshold, beam_width=3, max_new=20):
    results = []
    for row in rows:
        question = row['question']
        text = charbase.normalize_text(question)
        chars = list(text)
        quantities = q151.extract_quantities(question)
        conflicts = verify.detect_conflict(question)
        expected = None
        if row.get('program') is not None:
            expected = math_rt.execute(row['program'])['answer']
        elif row.get('expected_answer') is not None:
            expected = row['expected_answer']

        if not chars or conflicts or not quantities:
            if not chars:
                detail = 'missing_input'
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
                issues = []
            elif conflicts:
                detail = 'conflict_detected:' + ';'.join(conflicts)
                diagnosis = verify.diagnose_verification_failure(conflicts)
                issues = conflicts
            else:
                detail = 'missing_quantities'
                diagnosis = active_d.diagnose(dict(
                    status='abstained', detail=detail, oov_tokens=[],
                    predicted_tokens=[], question=question,
                    executed=False))
                issues = []
            results.append(dict(
                question_sha256=row.get('question_sha256'),
                skill=row.get('skill'),
                status='abstained', detail=detail,
                predicted_tokens=[], executed=False, answer=None,
                candidate_answer=None, expected_answer=expected,
                answer_correct=False, candidate_answer_correct=False,
                program_exact=False, confidence=None,
                extracted_quantities=[str(value) for value in quantities],
                used_quantities=[], unused_quantities=[],
                verification=dict(ok=False, issues=issues,
                                  stage='pre_generation_guard'),
                planner=dict(steps=0, operation_steps=0, recovered=False,
                             attempts=[], trace=[]),
                abstention=diagnosis))
            continue

        src_ids = [char_index.get(char, 1) for char in chars[:240]]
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
            diagnosis = _none_diagnosis()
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
                verification = dict(ok=True, issues=[],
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

        exact = bool(answer is not None and expected is not None
                     and str(answer) == str(expected))
        cand_answer = outcome.get('first_candidate_answer')
        candidate_exact = bool(
            cand_answer is not None and expected is not None
            and str(cand_answer) == str(expected))
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'),
            status=status, detail=detail,
            predicted_tokens=tokens, executed=executed, answer=answer,
            candidate_answer=cand_answer,
            expected_answer=expected,
            answer_correct=exact,
            candidate_answer_correct=candidate_exact,
            program_exact=bool(
                row.get('slot_program') is not None
                and tokens == q151.slot_program_tokens(row['slot_program'])),
            confidence=conf,
            extracted_quantities=[str(value) for value in quantities],
            used_quantities=used_quantities,
            unused_quantities=unused_quantities,
            verification=verification,
            planner=planner_info,
            abstention=diagnosis))
    return results
