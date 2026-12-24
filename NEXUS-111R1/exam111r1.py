"""NEXUS-111R1 cold examination with fixed parser-guided beam verification."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from model111r1 import evaluate_beam
from train111r1 import restore


def examine(release, core, base, lexical, family, head, folder, fit_path,
            prepared, emit, beam):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    study_combos = {tuple(item) for item in run['study_combos']}
    rows = load(exam_file)
    selection_parse = run['selection_parse']
    selection_reverse = run['selection_reverse']
    active, _ = restore(Path(selection_reverse['path']), core,
                        selection_reverse['sha256'])
    teacher, _ = restore(Path(selection_parse['path']), core,
                         selection_parse['sha256'])
    for parameter in teacher.parameters():
        parameter.requires_grad_(False)
    teacher.eval()
    metrics = evaluate_beam(active, teacher, rows, study_combos, width=beam)
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], selection_parse=selection_parse,
               selection_reverse=selection_reverse, beam_width=beam))
    write(folder / 'independent-exam.json', metrics)
    active_parse = metrics['parse_active']
    teacher_parse = metrics['parse_teacher']
    realization = metrics['realization']
    gates = dict(
        parse_exact=(active_parse['parse_exact_rate'] >= 0.80
                     and teacher_parse['parse_exact_rate'] >= 0.80),
        novel_parse_exact=(active_parse['novel_parse_exact_rate'] >= 0.70
                           and teacher_parse['novel_parse_exact_rate'] >= 0.70),
        realize_greedy=realization['greedy']['rate'] >= 0.80,
        realize_beam_verified=realization['beam_verified']['rate'] >= 0.80,
        novel_realize_beam_verified=realization['beam_verified']['novel_rate'] >= 0.70,
        arguments=active_parse['arguments_rate'] >= 0.80,
        historical_unchanged=core.unchanged(),
    )
    return dict(
        status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
        parse_active=active_parse, parse_teacher=teacher_parse,
        realization=realization, beam_width=beam,
        novel_candidates=metrics.get('novel_candidates', []),
        gates=gates, historical_exam='unchanged',
        note='NEXUS-111R1 staged parse->reverse diagnostic with fixed frozen-parser beam verification; legacy 094R1 gates not evaluated here.')
