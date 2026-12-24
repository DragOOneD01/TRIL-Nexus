"""NEXUS-116 cold examination: mutual parser/reverse model vs frozen NEXUS-115 anchor."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from corpus113 import contract_pairs
from exam115 import evaluate_contract, evaluate_open_lexemes
from model116 import evaluate_beam, parse_metrics
from probes115 import open_lexeme_probes
from train116 import restore, restore_source


def examine(release, core, base, lexical, family, head, folder, fit_path,
            prepared, emit, beam):
    run = load(Path(fit_path) / 'training.json')
    exam_file = Path(prepared) / 'exam.json'
    if run.get('training_pid') == os.getpid() or sha(exam_file) != run.get('exam'):
        raise ValueError('Cold exam custody check failed')
    study_combos = {tuple(item) for item in run['study_combos']}
    rows = load(exam_file)
    selection = run['selection']
    source_parse = run['source_parse']
    active, _ = restore(Path(selection['path']), core, selection['sha256'])
    anchor, _ = restore_source(Path(source_parse['path']), core,
                               source_parse['sha256'])
    for parameter in anchor.parameters():
        parameter.requires_grad_(False)
    anchor.eval()
    metrics = evaluate_beam(active, active, rows, study_combos, width=beam)
    parse_active = metrics['parse_active']
    parse_verifier = metrics['parse_teacher']
    parse_anchor = parse_metrics(anchor, rows, study_combos)
    metrics['parse_active'] = parse_active
    metrics['parse_teacher'] = parse_anchor
    metrics['parse_verifier'] = parse_verifier
    contract = evaluate_contract(active, active, contract_pairs(), beam)
    open_lexeme = evaluate_open_lexemes(active, anchor, open_lexeme_probes())
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], selection=selection,
               source_parse=source_parse, beam_width=beam))
    write(folder / 'independent-exam.json', dict(
        metrics=metrics, contract=contract, open_lexeme=open_lexeme))
    realization = metrics['realization']
    unseen = parse_active.get('by_predicate_class', {}).get('unseen_inflection', {})
    gates = dict(
        parse_exact=parse_active['parse_exact_rate'] >= 0.80,
        novel_parse_exact=parse_active['novel_parse_exact_rate'] >= 0.70,
        unseen_inflection_parse=unseen.get('parse_exact_rate', 0.0) >= 0.70,
        constraints_exact=parse_active['constraints_exact_rate'] >= 0.80,
        arguments=parse_active['arguments_rate'] >= 0.80,
        parse_preserved_ge_anchor=(parse_active['parse_exact_rate']
                                   >= parse_anchor['parse_exact_rate']),
        realize_greedy=realization['greedy']['rate'] >= 0.80,
        realize_beam_faithful=realization['beam_faithful']['rate'] >= 0.80,
        novel_realize_beam_faithful=realization['beam_faithful']['novel_rate'] >= 0.70,
        contract_distinct=(contract['schema_distinct_correct'] == contract['total_pairs']),
        contract_fidelity=(contract['left_fidelity_preserved'] == contract['total_pairs']
                           and contract['right_fidelity_preserved'] == contract['total_pairs']),
        historical_unchanged=core.unchanged(),
    )
    return dict(
        status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
        source_fit_dir=run.get('source_fit_dir'), source_parse=source_parse,
        source_reverse=run.get('source_reverse'),
        selection=selection,
        parse_active=parse_active, parse_teacher=parse_anchor,
        parse_anchor=parse_anchor, parse_verifier=parse_verifier,
        realization=realization, contract=contract, open_lexeme=open_lexeme,
        beam_width=beam, novel_candidates=metrics.get('novel_candidates', []),
        gates=gates, historical_exam='unchanged',
        note='NEXUS-116 conservative mutual parser/reverse learning diagnostic; frozen NEXUS-115 anchor parser is reference; legacy 094R1 gates not evaluated here.')
