"""NEXUS-107 cold examination over the held-out compositional relation split."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from model107 import evaluate
from train107 import restore


def examine(release, core, base, lexical, family, head, folder, fit_path, prepared, emit):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    selected = run['selection']
    model, _ = restore(Path(selected['path']), core, selected['sha256'])
    model.eval()
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], selection=selected))
    rows = load(exam_file)
    metrics = evaluate(model, rows)
    write(folder / 'independent-exam.json', metrics)
    gates = dict(
        parse_exact=metrics['parse_exact_rate'] >= 0.80,
        realize_semantic=metrics['realize_semantic_rate'] >= 0.80,
        arguments=metrics['arguments_rate'] >= 0.80,
        factor_heads=min(metrics['intent_rate'], metrics['relation_rate'],
                         metrics['structure_rate']) >= 0.90,
        historical_unchanged=core.unchanged(),
    )
    emit('EXAM', metrics=metrics, gates=gates)
    return dict(status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
                metrics=metrics, gates=gates,
                historical_exam='unchanged',
                note='Bounded factorized-language diagnostic; legacy 094R1 gates not evaluated here.')
