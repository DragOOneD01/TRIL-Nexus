"""NEXUS-113R1 cold examination with selectable active/frozen verifier."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from corpus113 import contract_pairs
from model110 import realize_semantic
from model111r1 import beam_realize
from model113r1 import (_summary, evaluate_beam, parse_metrics, semantic_key)
from train113r1 import restore


def _verified_realization(active, parser, row, width):
    greedy_tokens = realize_semantic(active, row)
    greedy_text = ' '.join(greedy_tokens)
    greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
    greedy_ok = bool(greedy_pred) and semantic_key(greedy_pred) == semantic_key(row)
    evaluated = []
    for candidate in beam_realize(active, row, width=width):
        text = candidate['text']
        pred = parser.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(row)
        evaluated.append(dict(text=text, tokens=candidate['tokens'],
                              score=candidate['score'], exact=exact,
                              predicted=_summary(pred)))
    chosen = next((item for item in evaluated if item['exact']), None)
    if chosen is None and evaluated:
        chosen = evaluated[0]
    return dict(greedy_text=greedy_text, greedy_exact=greedy_ok,
                chosen=chosen, candidate_count=len(evaluated))


def evaluate_contract(active, verifier, pairs, width):
    records = []
    for pair in pairs:
        left = pair['left']
        right = pair['right']
        left_v = verifier.parse_factors(left['text'])
        right_v = verifier.parse_factors(right['text'])
        left_active = active.parse_factors(left['text'])
        right_active = active.parse_factors(right['text'])
        left_exact_v = semantic_key(left_v) == semantic_key(left)
        right_exact_v = semantic_key(right_v) == semantic_key(right)
        left_exact_a = semantic_key(left_active) == semantic_key(left)
        right_exact_a = semantic_key(right_active) == semantic_key(right)
        observed_distinct = semantic_key(left_v) != semantic_key(right_v)
        left_real = _verified_realization(active, verifier, left, width)
        right_real = _verified_realization(active, verifier, right, width)
        left_chosen = left_real['chosen']
        right_chosen = right_real['chosen']
        left_tokens = left_chosen['tokens'] if left_chosen else []
        right_tokens = right_chosen['tokens'] if right_chosen else []
        records.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            left_text=left['text'], right_text=right['text'],
            observed_schema_distinct=observed_distinct,
            left_parse_exact_verifier=left_exact_v,
            right_parse_exact_verifier=right_exact_v,
            left_parse_exact_active=left_exact_a,
            right_parse_exact_active=right_exact_a,
            left_greedy_text=left_real['greedy_text'],
            left_greedy_exact=left_real['greedy_exact'],
            right_greedy_text=right_real['greedy_text'],
            right_greedy_exact=right_real['greedy_exact'],
            left_chosen_text=(left_chosen['text'] if left_chosen else None),
            left_chosen_exact=(left_chosen['exact'] if left_chosen else False),
            right_chosen_text=(right_chosen['text'] if right_chosen else None),
            right_chosen_exact=(right_chosen['exact'] if right_chosen else False),
            left_fidelity_token=pair['left_fidelity_token'],
            left_fidelity_preserved=pair['left_fidelity_token'] in left_tokens,
            right_fidelity_token=pair['right_fidelity_token'],
            right_fidelity_preserved=pair['right_fidelity_token'] in right_tokens))
    return dict(
        total_pairs=len(records),
        schema_distinct_correct=sum(1 for r in records if r['observed_schema_distinct']),
        left_parse_exact_verifier=sum(1 for r in records if r['left_parse_exact_verifier']),
        right_parse_exact_verifier=sum(1 for r in records if r['right_parse_exact_verifier']),
        left_parse_exact_active=sum(1 for r in records if r['left_parse_exact_active']),
        right_parse_exact_active=sum(1 for r in records if r['right_parse_exact_active']),
        left_beam_verified=sum(1 for r in records if r['left_chosen_exact']),
        right_beam_verified=sum(1 for r in records if r['right_chosen_exact']),
        left_fidelity_preserved=sum(1 for r in records if r['left_fidelity_preserved']),
        right_fidelity_preserved=sum(1 for r in records if r['right_fidelity_preserved']),
        fidelity_total=len(records) * 2,
        records=records)


def examine(release, core, base, lexical, family, head, folder, fit_path,
            prepared, emit, beam, verifier_mode):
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
    verifier = active if verifier_mode == 'active' else teacher
    metrics = evaluate_beam(active, verifier, rows, study_combos, width=beam)
    parse_active = metrics['parse_active']
    parse_verifier = metrics['parse_teacher']
    parse_teacher = parse_metrics(teacher, rows, study_combos)
    metrics['parse_active'] = parse_active
    metrics['parse_teacher'] = parse_teacher
    metrics['parse_verifier'] = parse_verifier
    contract = evaluate_contract(active, verifier, contract_pairs(), beam)
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], split=run.get('split'),
               verifier=verifier_mode, selection_parse=selection_parse,
               selection_reverse=selection_reverse, beam_width=beam))
    write(folder / 'independent-exam.json', dict(metrics=metrics,
                                                 contract=contract))
    realization = metrics['realization']
    gates = dict(
        parse_exact=(parse_active['parse_exact_rate'] >= 0.80
                     and parse_verifier['parse_exact_rate'] >= 0.80),
        novel_parse_exact=(parse_active['novel_parse_exact_rate'] >= 0.70
                           and parse_verifier['novel_parse_exact_rate'] >= 0.70),
        constraints_exact=(parse_active['constraints_exact_rate'] >= 0.80
                           and parse_verifier['constraints_exact_rate'] >= 0.80),
        realize_greedy=realization['greedy']['rate'] >= 0.80,
        realize_beam_verified=realization['beam_verified']['rate'] >= 0.80,
        novel_realize_beam_verified=realization['beam_verified']['novel_rate'] >= 0.70,
        arguments=parse_active['arguments_rate'] >= 0.80,
        contract_distinct=(contract['schema_distinct_correct'] == contract['total_pairs']),
        contract_fidelity=(contract['left_fidelity_preserved'] == contract['total_pairs']
                           and contract['right_fidelity_preserved'] == contract['total_pairs']),
        historical_unchanged=core.unchanged(),
    )
    return dict(
        status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
        split=run.get('split'), verifier=verifier_mode,
        parse_active=parse_active, parse_teacher=parse_teacher,
        parse_verifier=parse_verifier,
        realization=realization, contract=contract,
        beam_width=beam, novel_candidates=metrics.get('novel_candidates', []),
        gates=gates, historical_exam='unchanged',
        note='NEXUS-113R1 Semantic Contract v2 isolated revision; legacy 094R1 gates not evaluated here.')
