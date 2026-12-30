"""NEXUS-117R2 cold examination: hierarchy parse + decomposed faithful realization."""

import os
from pathlib import Path

from corpus091r3 import load, sha, write
from probes117r2 import contract_pairs117, open_lexeme_probes
from model117r2 import _summary, parse_metrics, semantic_key
from realizer117r2 import (composed_candidates, evaluate_composed,
                           greedy_composed_text)
from train117r2 import restore


def _verified_realization(active, parser, row, width):
    greedy_text = ' '.join(greedy_composed_text(active, row))
    greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
    greedy_ok = (bool(greedy_pred) and
                 semantic_key(greedy_pred) == semantic_key(row))
    evaluated = []
    for candidate in composed_candidates(active, row, width=width):
        text = candidate['text']
        pred = parser.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(row)
        evaluated.append(dict(
            text=text, tokens=candidate['tokens'], score=candidate['score'],
            exact=exact, path=candidate['path'], predicted=_summary(pred)))
    chosen = next((item for item in evaluated if item['exact']), None)
    if chosen is None and evaluated:
        chosen = evaluated[0]
    return dict(greedy_text=greedy_text, greedy_exact=greedy_ok,
                chosen=chosen, candidate_count=len(evaluated))


def evaluate_contract(active, parser, pairs, width):
    records = []
    for pair in pairs:
        left, right = pair['left'], pair['right']
        left_p = parser.parse_factors(left['text'])
        right_p = parser.parse_factors(right['text'])
        left_exact = semantic_key(left_p) == semantic_key(left)
        right_exact = semantic_key(right_p) == semantic_key(right)
        observed_distinct = semantic_key(left_p) != semantic_key(right_p)
        left_real = _verified_realization(active, parser, left, width)
        right_real = _verified_realization(active, parser, right, width)
        left_chosen, right_chosen = left_real['chosen'], right_real['chosen']
        left_tokens = left_chosen['tokens'] if left_chosen else []
        right_tokens = right_chosen['tokens'] if right_chosen else []
        records.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            left_text=left['text'], right_text=right['text'],
            observed_schema_distinct=observed_distinct,
            left_parse_exact=left_exact, right_parse_exact=right_exact,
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
        left_parse_exact=sum(1 for r in records if r['left_parse_exact']),
        right_parse_exact=sum(1 for r in records if r['right_parse_exact']),
        left_beam_verified=sum(1 for r in records if r['left_chosen_exact']),
        right_beam_verified=sum(1 for r in records if r['right_chosen_exact']),
        left_fidelity_preserved=sum(1 for r in records if r['left_fidelity_preserved']),
        right_fidelity_preserved=sum(1 for r in records if r['right_fidelity_preserved']),
        fidelity_total=len(records) * 2,
        records=records)


def evaluate_open_lexemes(active, teacher, probes):
    records = []
    for probe in probes:
        gold = probe['gold']
        active_pred = active.parse_factors(gold['text'])
        teacher_pred = teacher.parse_factors(gold['text'])
        active_exact = semantic_key(active_pred) == semantic_key(gold)
        teacher_exact = semantic_key(teacher_pred) == semantic_key(gold)
        records.append(dict(
            id=probe['id'], text=gold['text'], gold=_summary(gold),
            active_prediction=_summary(active_pred),
            teacher_prediction=_summary(teacher_pred),
            active_exact=active_exact, teacher_exact=teacher_exact))
    return dict(
        total=len(records),
        active_exact=sum(1 for r in records if r['active_exact']),
        teacher_exact=sum(1 for r in records if r['teacher_exact']),
        records=records)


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
    metrics = evaluate_composed(active, active, rows, study_combos, width=beam)
    metrics['parse_active'] = parse_metrics(active, rows, study_combos)
    metrics['parse_teacher'] = parse_metrics(teacher, rows, study_combos)
    contract = evaluate_contract(active, active, contract_pairs117(), beam)
    open_lexeme = evaluate_open_lexemes(active, teacher, open_lexeme_probes())
    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               arm=run.get('arm'), exam=run['exam'],
               selection_parse=selection_parse,
               selection_reverse=selection_reverse, beam_width=beam))
    write(folder / 'independent-exam.json', dict(
        arm=run.get('arm'), metrics=metrics, contract=contract,
        open_lexeme=open_lexeme))
    realization = metrics['realization']
    unseen = metrics['parse_active'].get('by_predicate_class', {}).get(
        'unseen_inflection', {})
    unseen_rate = unseen.get('parse_exact_rate', 0.0)
    gates = dict(
        parse_exact=metrics['parse_active']['parse_exact_rate'] >= 0.80,
        novel_parse_exact=metrics['parse_active']['novel_parse_exact_rate'] >= 0.70,
        unseen_inflection_parse=unseen_rate >= 0.70,
        constraints_exact=metrics['parse_active']['constraints_exact_rate'] >= 0.80,
        arguments=metrics['parse_active']['arguments_rate'] >= 0.80,
        type_category=metrics['parse_active']['type_category_rate'] >= 0.80,
        item_category=metrics['parse_active']['item_category_rate'] >= 0.80,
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
        arm=run.get('arm'),
        parse_active=metrics['parse_active'], parse_teacher=metrics['parse_teacher'],
        realization=realization, contract=contract,
        open_lexeme=open_lexeme, beam_width=beam,
        novel_candidates=metrics.get('novel_candidates', []),
        gates=gates, historical_exam='unchanged',
        note=('NEXUS-117R2 hierarchical type curriculum + decomposed faithful '
              'realization diagnostic; promotion NONE.'))
