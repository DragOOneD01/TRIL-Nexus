"""NEXUS-158A dev-only precision-targeted confidence calibration.

155A calibration only required accepted wrong <= accepted correct, so it chose
a low threshold with 66 dev wrong / 81 sealed wrong. 158A selects the threshold
that maximizes accepted correct subject to accepted precision >= min_precision
(default 0.85), falling back to abstain-all if no threshold qualifies.
"""


def calibrate_threshold_precision(dev_results, min_precision=0.85):
    candidates = [
        row for row in dev_results
        if row.get('answer') is not None
        and isinstance(row.get('verification'), dict)
        and row['verification'].get('ok') is True
        and row.get('confidence') is not None]
    correct = [row for row in candidates if row.get('answer_correct')]
    wrong = [row for row in candidates if not row.get('answer_correct')]
    actual_pos = len(correct)
    base = dict(
        target_min_precision=float(min_precision),
        dev_total=len(dev_results),
        dev_candidates=len(candidates),
        dev_correct_candidates=len(correct),
        dev_wrong_candidates=len(wrong),
        gold_used_for_calibration=True,
        calibration_scope='curriculum dev selection only')
    if not candidates:
        return dict(
            **base, threshold=1.000001,
            policy='no_dev_verified_candidates_fallback_abstain_all',
            dev_accepted_correct=0, dev_accepted_wrong=0,
            dev_precision=None, dev_recall=None, dev_f1=None,
            dev_correct_coverage=None)
    thresholds = sorted({float(row['confidence']) for row in candidates})
    best = None
    for threshold in thresholds:
        accepted = [row for row in candidates
                    if float(row['confidence']) >= threshold]
        tp = sum(1 for row in accepted if row.get('answer_correct'))
        fp = len(accepted) - tp
        if tp < 1:
            continue
        precision = tp / len(accepted) if accepted else 0.0
        if precision + 1e-12 < float(min_precision):
            continue
        key = (tp, -fp, threshold)
        if best is None or key > best[0]:
            best = (key, threshold, len(accepted), tp, fp, precision)
    if best is None:
        return dict(
            **base, threshold=max(1.000001, max(thresholds) + 1e-6),
            policy=('no_dev_threshold_reaches_min_precision; '
                    'fallback_abstain_all'),
            dev_accepted_correct=0, dev_accepted_wrong=0,
            dev_precision=None, dev_recall=0.0, dev_f1=0.0,
            dev_correct_coverage=0.0)
    _key, threshold, answered, tp, fp, precision = best
    recall = tp / actual_pos if actual_pos else 0.0
    f1 = (2 * precision * recall / (precision + recall)
          if (precision + recall) else 0.0)
    return dict(
        **base, threshold=float(threshold),
        policy=('maximize dev accepted correct subject to accepted precision '
                '>= target_min_precision; ties prefer fewer wrong then higher '
                'threshold'),
        dev_accepted_correct=tp, dev_accepted_wrong=fp,
        dev_precision=precision, dev_recall=recall, dev_f1=f1,
        dev_correct_coverage=(tp / len(dev_results) if dev_results else None))


def selfcheck():
    rows = [
        dict(answer=1, verification={'ok': True}, confidence=0.9,
             answer_correct=True),
        dict(answer=2, verification={'ok': True}, confidence=0.8,
             answer_correct=True),
        dict(answer=3, verification={'ok': True}, confidence=0.7,
             answer_correct=False),
        dict(answer=4, verification={'ok': True}, confidence=0.6,
             answer_correct=False),
    ]
    cal = calibrate_threshold_precision(rows, min_precision=0.85)
    bad = calibrate_threshold_precision([
        dict(answer=3, verification={'ok': True}, confidence=0.9,
             answer_correct=False),
        dict(answer=4, verification={'ok': True}, confidence=0.7,
             answer_correct=False)], min_precision=0.99)
    checks = dict(
        selects_high_precision_threshold=bool(
            abs(cal['threshold'] - 0.8) < 1e-12
            and cal['dev_accepted_correct'] == 2
            and cal['dev_accepted_wrong'] == 0
            and cal['dev_precision'] == 1.0),
        fallback_abstains_all=bool(
            bad['threshold'] > 1.0
            and bad['dev_accepted_correct'] == 0
            and 'fallback_abstain_all' in bad['policy']),
        no_candidates_fallback=bool(
            calibrate_threshold_precision([])['threshold'] > 1.0),
    )
    return dict(checks=checks, all_ok=all(checks.values()),
                sample_calibration=cal)
