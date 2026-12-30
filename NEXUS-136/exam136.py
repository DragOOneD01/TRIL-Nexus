"""NEXUS-136 cold examination on the sealed held-out-composition exam."""

from collections import Counter
import os
from pathlib import Path

import torch

from corpus091r3 import load, sha, write
from model136 import HRLAdapter
from train136 import restore, select_objective, _native_evaluate


def _gate_emit(emit):
    def gate_emit(event, result):
        emit('ARCHITECTURAL_GATE', gate_event=event,
             gate_id=result.get('id'), passed=result.get('passed'))
    return gate_emit


def evaluate_exam(core, model, adapter, rows, hrl_mode):
    counts = Counter()
    by_action = {}
    by_template = {}
    details = []
    for row in rows:
        objective, chosen, candidates = select_objective(
            model, adapter, row['text'], hrl_mode)
        candidate_recall = any(
            cand['frame']['objective'] == row['expected_objective']
            for cand in candidates)
        exact = objective == row['expected_objective']
        native = (_native_evaluate(core, row, objective)
                  if objective is not None else
                  dict(executed=False, answer=None, status=None, issue=None))
        answer_ok = bool(
            native['executed']
            and native['answer'] == row['expected_answer'])
        action = row['action_concept']
        template = row['template']
        for bucket, key in ((by_action, action), (by_template, template)):
            item = bucket.setdefault(key, Counter())
            item['total'] += 1
            item['candidate_recall'] += int(candidate_recall)
            item['objective_exact'] += int(exact)
            item['native_executed'] += int(native['executed'])
            item['answer_correct'] += int(answer_ok)
        counts['total'] += 1
        counts['candidate_recall'] += int(candidate_recall)
        counts['objective_exact'] += int(exact)
        counts['native_executed'] += int(native['executed'])
        counts['answer_correct'] += int(answer_ok)
        details.append(dict(
            id=row['id'], text=row['text'], action=action,
            template=template, expected=row['expected_objective'],
            selected=objective, objective_exact=exact,
            candidate_recall=candidate_recall,
            native_status=native['status'],
            native_answer=native['answer'],
            expected_answer=row['expected_answer'],
            answer_correct=answer_ok, candidate_count=len(candidates)))

    def rate_dict(source):
        total = max(1, source['total'])
        return dict(
            total=source['total'],
            candidate_recall=source['candidate_recall'],
            candidate_recall_rate=source['candidate_recall'] / total,
            objective_exact=source['objective_exact'],
            objective_exact_rate=source['objective_exact'] / total,
            native_executed=source['native_executed'],
            native_executed_rate=source['native_executed'] / total,
            answer_correct=source['answer_correct'],
            answer_correct_rate=source['answer_correct'] / total,
        )

    return dict(
        overall=rate_dict(counts),
        by_action={key: rate_dict(value)
                   for key, value in sorted(by_action.items())},
        by_template={str(key): rate_dict(value)
                      for key, value in sorted(by_template.items())},
        details=details)


def examine(release, core, base, lexical, family, head, folder, fit_path,
            prepared, emit, args=None):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    rows = load(exam_file)
    arms = {}
    for arm, selection in run['selections'].items():
        model, adapter, record = restore(Path(selection['path']), core)
        metrics = evaluate_exam(core, model, adapter, rows,
                                selection['hrl_mode'])
        metrics['checkpoint'] = dict(
            path=selection['path'], sha256=selection['sha256'],
            step=selection.get('step'),
            hrl_mode=selection['hrl_mode'],
            curriculum=selection['curriculum'],
            unchanged=sha(Path(selection['path'])) == selection['sha256'])
        arms[arm] = metrics
        emit('EXAM_ARM', arm=arm, overall=metrics['overall'])
        del model, adapter
        if core.rt.d.type == 'cuda':
            torch.cuda.empty_cache()
    write(folder / 'independent-exam.json', dict(arms=arms))
    access_emit = _gate_emit(emit)
    tests = release.run_architecture(core, base, lexical, family,
                                     access_emit, head)
    write(folder / 'native-access.json', dict(tests=tests))
    native_access_pass = bool(
        len(tests) == 11 and all(test.get('passed') for test in tests))
    native_access_failed = [test.get('id') for test in tests
                            if not test.get('passed')]
    retained = release.old.retention(core, folder)
    retention = {key: list(value) for key, value in retained.items()}
    expected_retention = dict(
        inventory=[48, 48], relation=[32, 32], conversation=[28, 28],
        math=[5, 5], transformations=[43, 43])
    retention_match = retention == expected_retention
    write(folder / 'retention.json', dict(
        counts=retention, expected=expected_retention, match=retention_match))
    historical_unchanged = bool(core.unchanged())
    gates = dict(
        historical_core_unchanged=historical_unchanged,
        native_access_regressions=native_access_pass,
        native_retention=retention_match,
    )
    return dict(
        status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
        arms={arm: dict(
            overall=item['overall'], by_action=item['by_action'],
            by_template=item['by_template'],
            checkpoint=item['checkpoint']) for arm, item in arms.items()},
        native_access_passed=sum(1 for test in tests if test.get('passed')),
        native_access_total=len(tests),
        native_access_failed=native_access_failed,
        retention=retention,
        retention_match=retention_match,
        historical_unchanged=historical_unchanged,
        gates=gates,
        note=('NEXUS-136 concept-grounded cold examination; 2 curriculum '
              'arms x 2 HRL modes; frozen historical core; trainable variant '
              'trains a new NEXUS-136 HRL grounding adapter only; human '
              'semantic audit pending; promotion NONE.'))
