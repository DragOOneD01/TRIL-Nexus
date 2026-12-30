"""NEXUS-132 cold examination for Semantic Contract v3.

Examines the sealed v3 exam with the active reverse checkpoint and the frozen
Stage-A parse anchor as independent parser verifier.  Reports structural
relation preservation, lexeme preservation, held-out combination behavior and
writes a human semantic audit CSV with empty human labels (audit pending).
No training or checkpoint modification occurs here.  Loss is not evaluated.
"""

import csv
import os
from pathlib import Path

import torch

from corpus091r3 import load, sha, write
from model110 import realize_semantic
from model132 import (beam_realize132, evaluate_beam132, parse_metrics,
                      semantic_key, _summary)
from corpus132 import tokenize
from probes132 import relation_contrast_cases
from train132 import restore


def _min_relation_rate(metrics):
    buckets = metrics.get('by_relation', {})
    values = [bucket.get('parse_exact_rate', 0.0)
              for bucket in buckets.values() if bucket.get('total')]
    return min(values) if values else 0.0


@torch.no_grad()
def evaluate_contrast(active, anchor, cases, pairs, width=16, max_len=32):
    active.eval()
    anchor.eval()
    records = []
    active_keys, anchor_keys = {}, {}
    for case in cases:
        gold = case['gold']
        text = case['text']
        active_pred = active.parse_factors(text)
        anchor_pred = anchor.parse_factors(text)
        active_keys[case['id']] = semantic_key(active_pred)
        anchor_keys[case['id']] = semantic_key(anchor_pred)
        active_exact = semantic_key(active_pred) == semantic_key(gold)
        anchor_exact = semantic_key(anchor_pred) == semantic_key(gold)
        greedy_tokens = realize_semantic(active, gold)
        greedy_text = ' '.join(greedy_tokens)
        greedy_active_pred = (active.parse_factors(greedy_text)
                              if greedy_text else None)
        greedy_anchor_pred = (anchor.parse_factors(greedy_text)
                              if greedy_text else None)
        greedy_active_exact = (bool(greedy_active_pred)
                               and semantic_key(greedy_active_pred)
                               == semantic_key(gold))
        greedy_anchor_exact = (bool(greedy_anchor_pred)
                               and semantic_key(greedy_anchor_pred)
                               == semantic_key(gold))
        greedy_lexeme = case['expected_verb'] in greedy_tokens
        greedy_exact_text = greedy_tokens == tokenize(gold['text'])
        beam_eval = []
        for candidate in beam_realize132(active, gold, width=width,
                                         max_len=max_len):
            ctext = candidate['text']
            cpred = anchor.parse_factors(ctext) if ctext else None
            cexact = (bool(cpred)
                      and semantic_key(cpred) == semantic_key(gold))
            beam_eval.append(dict(
                text=ctext,
                exact=cexact,
                lexeme_preserved=case['expected_verb'] in candidate['tokens'],
                exact_text=candidate['tokens'] == tokenize(gold['text'])))
        lexeme_verified = next(
            (item for item in beam_eval
             if item['exact'] and item['lexeme_preserved']), None)
        records.append(dict(
            id=case['id'], category=case['category'], contrast=case['contrast'],
            pair_id=case['pair_id'], relation=case['relation'],
            expected_verb=case['expected_verb'], gold_text=gold['text'],
            active_parser_exact=active_exact,
            anchor_parser_exact=anchor_exact,
            active_prediction=_summary(active_pred),
            anchor_prediction=_summary(anchor_pred),
            greedy_text=greedy_text,
            greedy_active_parse_exact=greedy_active_exact,
            greedy_anchor_parse_exact=greedy_anchor_exact,
            greedy_lexeme_preserved=greedy_lexeme,
            greedy_exact_text=greedy_exact_text,
            beam_exact_any=any(item['exact'] for item in beam_eval),
            beam_lexeme_verified_any=bool(lexeme_verified),
            beam_lexeme_verified_text=(
                lexeme_verified['text'] if lexeme_verified else None),
            beam_candidates=beam_eval,
            note=case.get('note', '')))

    by_id = {row['id']: row for row in records}
    pair_rows = []
    for pair in pairs:
        left = by_id[pair['left_id']]
        right = by_id[pair['right_id']]
        pair_rows.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            category=pair['category'],
            left_id=pair['left_id'], right_id=pair['right_id'],
            left_relation=pair['left_relation'],
            right_relation=pair['right_relation'],
            left_gold_text=left['gold_text'],
            right_gold_text=right['gold_text'],
            left_active_parser_exact=left['active_parser_exact'],
            right_active_parser_exact=right['active_parser_exact'],
            left_anchor_parser_exact=left['anchor_parser_exact'],
            right_anchor_parser_exact=right['anchor_parser_exact'],
            active_parser_both_exact=bool(
                left['active_parser_exact'] and right['active_parser_exact']),
            anchor_parser_both_exact=bool(
                left['anchor_parser_exact'] and right['anchor_parser_exact']),
            parser_active_distinct=bool(
                active_keys[pair['left_id']] != active_keys[pair['right_id']]),
            parser_anchor_distinct=bool(
                anchor_keys[pair['left_id']] != anchor_keys[pair['right_id']]),
            greedy_both_anchor_parse_exact=bool(
                left['greedy_anchor_parse_exact']
                and right['greedy_anchor_parse_exact']),
            greedy_both_lexeme_preserved=bool(
                left['greedy_lexeme_preserved']
                and right['greedy_lexeme_preserved']),
            greedy_left_text=left['greedy_text'],
            greedy_right_text=right['greedy_text'],
            beam_both_lexeme_verified=bool(
                left['beam_lexeme_verified_any']
                and right['beam_lexeme_verified_any']),
        ))

    def count(name):
        return sum(1 for row in records if row[name])

    pair_total = len(pair_rows)
    return dict(
        total=len(records),
        active_parser_exact=count('active_parser_exact'),
        anchor_parser_exact=count('anchor_parser_exact'),
        greedy_active_parse_exact=count('greedy_active_parse_exact'),
        greedy_anchor_parse_exact=count('greedy_anchor_parse_exact'),
        greedy_lexeme_preserved=count('greedy_lexeme_preserved'),
        greedy_exact_text=count('greedy_exact_text'),
        beam_exact_any=count('beam_exact_any'),
        beam_lexeme_verified_any=count('beam_lexeme_verified_any'),
        pair_total=pair_total,
        pairs_active_both_exact=sum(
            1 for row in pair_rows if row['active_parser_both_exact']),
        pairs_anchor_both_exact=sum(
            1 for row in pair_rows if row['anchor_parser_both_exact']),
        pairs_active_distinct=sum(
            1 for row in pair_rows if row['parser_active_distinct']),
        pairs_anchor_distinct=sum(
            1 for row in pair_rows if row['parser_anchor_distinct']),
        pairs_greedy_both_exact=sum(
            1 for row in pair_rows
            if row['greedy_both_anchor_parse_exact']),
        pairs_greedy_both_lexeme=sum(
            1 for row in pair_rows if row['greedy_both_lexeme_preserved']),
        pairs_beam_both_lexeme=sum(
            1 for row in pair_rows if row['beam_both_lexeme_verified']),
        pairs=pair_rows,
        records=records)


def write_human_audit(folder, contrast, exam_records):
    rows = []
    for record in contrast['records']:
        rows.append(dict(
            split='contrast_probe', id=record['id'],
            category=record['category'], relation=record['relation'],
            gold_text=record['gold_text'], gold_verb=record['expected_verb'],
            generated_text=record['greedy_text'],
            greedy_parse_exact=record['greedy_anchor_parse_exact'],
            greedy_lexeme_preserved=record['greedy_lexeme_preserved'],
            greedy_exact_text=record['greedy_exact_text'],
            human_semantic_preserved='', human_notes=''))
    for record in exam_records:
        rows.append(dict(
            split='sealed_exam', id=record['id'],
            category=record['structure'], relation=record['relation'],
            gold_text=record['gold_text'],
            gold_verb=record.get('lexical_verb'),
            generated_text=record['greedy_text'],
            greedy_parse_exact=record['greedy_exact'],
            greedy_lexeme_preserved=record['greedy_lexeme_preserved'],
            greedy_exact_text=record['greedy_exact_text'],
            human_semantic_preserved='', human_notes=''))
    fieldnames = [
        'split', 'id', 'category', 'relation', 'gold_text', 'gold_verb',
        'generated_text', 'greedy_parse_exact', 'greedy_lexeme_preserved',
        'greedy_exact_text', 'human_semantic_preserved', 'human_notes',
    ]
    path = Path(folder) / 'semantic-preservation-human-audit.csv'
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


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
    anchor, _ = restore(Path(selection_parse['path']), core,
                        selection_parse['sha256'])
    for parameter in anchor.parameters():
        parameter.requires_grad_(False)
    anchor.eval()

    parse_active = parse_metrics(active, rows, study_combos,
                                 encoder='structural')
    parse_active_entity = parse_metrics(active, rows, study_combos,
                                        encoder='entity_mask')
    parse_anchor = parse_metrics(anchor, rows, study_combos,
                                 encoder='structural')
    realization = evaluate_beam132(active, anchor, rows, study_combos,
                                   width=beam)
    cases, pairs = relation_contrast_cases()
    contrast = evaluate_contrast(active, anchor, cases, pairs, width=beam)

    write(folder / 'custody.json',
          dict(pid=os.getpid(), training_pid=run['training_pid'],
               exam=run['exam'], selection_parse=selection_parse,
               selection_reverse=selection_reverse, beam_width=beam,
               verifier='frozen NEXUS-132 Stage-A parse anchor'))
    write(folder / 'exam-records.json',
          dict(realization_records=realization['records'],
               contrast_records=contrast['records']))
    write_human_audit(folder, contrast, realization['records'])

    realization_buckets = realization['realization']
    contrast_summary = {
        key: value for key, value in contrast.items()
        if key not in ('records', 'pairs')
    }
    gates = dict(
        parse_exact=parse_active['parse_exact_rate'] >= 0.80,
        novel_parse_exact=parse_active['novel_parse_exact_rate'] >= 0.70,
        relation_class_floor=_min_relation_rate(parse_active) >= 0.70,
        constraints_exact=parse_active['constraints_exact_rate'] >= 0.80,
        arguments=parse_active['arguments_rate'] >= 0.80,
        parse_entity_mask=parse_active_entity['parse_exact_rate'] >= 0.80,
        realize_greedy=realization_buckets['greedy']['rate'] >= 0.80,
        realize_greedy_lexeme=realization_buckets['greedy_lexeme']['rate'] >= 0.80,
        realize_beam_verified=realization_buckets['beam_verified']['rate'] >= 0.80,
        realize_beam_lexeme=realization_buckets['beam_lexeme_verified']['rate'] >= 0.80,
        novel_realize_greedy=realization_buckets['greedy']['novel_rate'] >= 0.70,
        novel_realize_greedy_lexeme=(
            realization_buckets['greedy_lexeme']['novel_rate'] >= 0.70),
        contract_pairs_parser_distinct=(
            contrast['pairs_anchor_distinct'] == contrast['pair_total']),
        contract_pairs_greedy_lexeme=(
            contrast['pairs_greedy_both_lexeme'] == contrast['pair_total']),
        historical_unchanged=core.unchanged(),
    )
    write(folder / 'independent-exam.json', dict(
        parse_active=parse_active,
        parse_active_entity=parse_active_entity,
        parse_anchor=parse_anchor,
        realization=realization_buckets,
        contrast_summary=contrast_summary,
        contrast_pairs=contrast['pairs'],
        gates=gates,
        human_audit='semantic-preservation-human-audit.csv; labels pending'))
    return dict(
        status='DIAGNOSTIC', teacher_calls=0, promotion='NONE',
        selection_parse=selection_parse, selection_reverse=selection_reverse,
        parse_active=parse_active, parse_active_entity=parse_active_entity,
        parse_anchor=parse_anchor,
        realization=realization_buckets,
        realization_verifier='frozen NEXUS-132 Stage-A parse anchor',
        contrast=contrast_summary,
        contrast_pairs=contrast['pairs'],
        human_audit_file='semantic-preservation-human-audit.csv',
        beam_width=beam, gates=gates, historical_exam='unchanged',
        note=('NEXUS-132 Semantic Contract v3 diagnostic. New contract v3 model '
              'trained from scratch; no v2 weights loaded; no external LLM; '
              'loss is optimization telemetry only; human semantic audit labels '
              'remain pending; promotion NONE.'))
