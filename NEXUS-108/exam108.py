"""NEXUS-108 cold examination: factorized vs flat on held-out combinations."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from model108 import evaluate
from train108 import restore


def examine(release, core, base, lexical, family, head, folder, fit_path, prepared, emit):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    study_combos = {tuple(item) for item in run['study_combos']}
    rows = load(exam_file)
    models = {}
    metrics = {}
    for label, selection in (('factor', run['selection']), ('flat', run['selection_flat'])):
        model, _ = restore(Path(selection['path']), core, selection['sha256'])
        model.eval()
        models[label] = model
        metrics[label] = evaluate(model, rows, study_combos)
        emit('EXAM_MODEL', model=label, metrics=metrics[label])
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], selection=run['selection'],
               selection_flat=run['selection_flat']))
    write(folder / 'independent-exam.json', metrics)
    factor = metrics['factor']
    flat = metrics['flat']
    gates = dict(
        parse_exact=factor['parse_exact_rate'] >= 0.80,
        novel_parse_exact=factor['novel_parse_exact_rate'] >= 0.70,
        realize_semantic=factor['realize_semantic_rate'] >= 0.80,
        arguments=factor['arguments_rate'] >= 0.80,
        factor_beats_flat=(factor['parse_exact_rate'] > flat['parse_exact_rate']
                           or factor['novel_parse_exact_rate'] > flat['novel_parse_exact_rate']),
        historical_unchanged=core.unchanged(),
    )
    return dict(status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
                metrics_factorized=factor, metrics_flat=flat, gates=gates,
                historical_exam='unchanged',
                note='Harder factorized-language diagnostic; legacy 094R1 gates not evaluated here.')
