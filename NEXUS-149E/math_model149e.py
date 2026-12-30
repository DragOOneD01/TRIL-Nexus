"""NEXUS-149E verified runtime evaluator for known-vocabulary cases.

Reuses the fixed 149CR3/149D modules read-only. Extends the fail-closed route
with a pre-generation explicit-conflict guard and a post-generation semantic
verification gate (program structure coverage, quantity-binding multiset,
fraction semantic invariants). Rejected candidates never become answers.
"""

import math_model149c as base_model
import math_model149d as model_d
import math_runtime149b as math_rt
import active_abstention149d as active_d
import verification149e as verify


def predict_one(model, vocab, index, question, device, covered, max_new=20):
    tokens = base_model.tokenize(question)
    oov = sorted(set(token for token in tokens if token not in index))
    conflicts = verify.detect_conflict(question)
    if conflicts:
        issues = conflicts
        return dict(
            status='abstained',
            detail='conflict_detected:' + ';'.join(issues),
            oov_tokens=oov,
            predicted_tokens=[], executed=False, answer=None,
            candidate_answer=None,
            verification=dict(
                ok=False, issues=issues, stage='pre_generation_conflict_guard'),
            verification_issues=issues,
        )

    raw = model_d.predict_one(
        model, vocab, index, question, device, max_new=max_new)
    result = dict(raw)
    result['candidate_answer'] = raw['answer']
    verification = dict(
        ok=True, issues=[], stage='not_applicable',
        signature_name=None, signature_covered=None)
    if raw['status'] == 'verified_answer' and raw['predicted_tokens']:
        try:
            program = base_model.parse_program(raw['predicted_tokens'])
        except Exception:
            program = None
        if program is None:
            verification = dict(
                ok=False, issues=['program_parse_recheck_failed'],
                stage='post_generation_verification',
                signature_name=None, signature_covered=False)
        else:
            verification = verify.verify_program(question, program, covered)
            verification['stage'] = 'post_generation_verification'
        if not verification['ok']:
            result['status'] = 'abstained'
            result['detail'] = (
                'verification_failed:' + ';'.join(verification['issues']))
            result['executed'] = False
            result['answer'] = None
    result['verification'] = verification
    result['verification_issues'] = list(verification.get('issues') or [])
    return result


def diagnose(raw, question):
    if raw.get('verification_issues'):
        diagnosis = verify.diagnose_verification_failure(
            raw['verification_issues'])
        diagnosis['provenance']['question'] = question
        return diagnosis
    return active_d.diagnose(dict(
        status=raw['status'], detail=raw['detail'],
        oov_tokens=raw['oov_tokens'],
        predicted_tokens=raw['predicted_tokens'],
        question=question, executed=raw['executed']))


def evaluate_rows(model, vocab, rows, device, covered, max_new=20):
    index = {word: i for i, word in enumerate(vocab)}
    results = []
    for row in rows:
        raw = predict_one(
            model, vocab, index, row['question'], device, covered,
            max_new=max_new)
        expected = None
        if row.get('program') is not None:
            expected = math_rt.execute(row['program'])['answer']
        exact = bool(raw['answer'] is not None and expected is not None
                     and str(raw['answer']) == str(expected))
        candidate_exact = bool(
            raw.get('candidate_answer') is not None and expected is not None
            and str(raw['candidate_answer']) == str(expected))
        diagnosis = diagnose(raw, row['question'])
        results.append(dict(
            question_sha256=row.get('question_sha256'),
            skill=row.get('skill'),
            status=raw['status'], detail=raw['detail'],
            oov_tokens=raw['oov_tokens'],
            predicted_tokens=raw['predicted_tokens'],
            executed=raw['executed'], answer=raw['answer'],
            candidate_answer=raw.get('candidate_answer'),
            expected_answer=expected,
            answer_correct=exact,
            candidate_answer_correct=candidate_exact,
            program_exact=bool(
                row.get('program') is not None
                and raw['predicted_tokens']
                == base_model.program_tokens(row['program'])),
            verification=raw.get('verification'),
            abstention=diagnosis,
        ))
    return results
