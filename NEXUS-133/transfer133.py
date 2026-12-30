"""NEXUS-133 transfer evaluation on frozen NEXUS-132 contract-v3 checkpoints.

Inference-only: no training, optimizer updates, weight changes or checkpoint
modification.  Gold frames are scoring-only.  Variants:
- structural: NEXUS-132 grammar structural mask (primary);
- entity_mask: study-entity mask (diagnostic);
- raw_no_mask: no mask (diagnostic).
Realization is greedy/beam from the frozen NEXUS-132 reverse checkpoint and is
verified by the frozen NEXUS-132 Stage-A parse anchor.
"""

import csv
import json
from pathlib import Path

import torch

from cognition094 import PARENT_SHA
from corpus091r3 import sha
from model110 import ROLES, realize_semantic
from model132 import (Factor132, beam_realize132, encode_with_mask132,
                      _parse_with_encoder, _summary, semantic_key, tokenize,
                      constraint_values)
from probes133 import build_cases


VERSION = 'NEXUS-133'
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHECKPOINT_DIR = ROOT / 'NEXUS-132/runs/contract-v3-v1'
ANCHOR_NAME = 'parse-step-0512.pt'
ACTIVE_NAME = 'reverse-step-0512.pt'
VARIANTS = ('structural', 'entity_mask', 'raw_no_mask')


def _encode_parse_raw(model, raw_tokens):
    return encode_with_mask132(model, raw_tokens, set())


def parse_variant(model, text, variant):
    if variant == 'structural':
        return model.parse_factors(text)
    if variant == 'entity_mask':
        return model.parse_factors_entity_mask(text)
    if variant == 'raw_no_mask':
        return _parse_with_encoder(model, text, _encode_parse_raw)
    raise ValueError(f'Unknown variant: {variant}')


def load_checkpoint(path, core):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Checkpoint not found: {path}')
    digest = sha(path)
    sidecar = path.with_suffix('.sha256')
    if not sidecar.is_file():
        raise ValueError(f'Checkpoint sidecar missing: {sidecar}')
    receipt = sidecar.read_text(encoding='ascii').strip()
    if digest != receipt:
        raise ValueError(f'Checkpoint integrity mismatch: {path}')
    record = torch.load(path, map_location='cpu', weights_only=True)
    if record.get('version') != 'NEXUS-132' or record.get('parent') != PARENT_SHA:
        raise ValueError(f'Unexpected checkpoint ancestry: {path}')
    model = Factor132(record['vocabulary'], core.engine.academy)
    model.entity_words = set(record.get('entity_words', []))
    model = model.to(core.rt.d)
    model.load_state_dict(record['weights'], strict=True)
    model.eval()
    for parameter in model.parameters():
        parameter.requires_grad_(False)
    info = dict(
        path=str(path), sha256=digest, version=record.get('version'),
        stage=record.get('stage'), step=record.get('step'),
        seed=record.get('seed'), vocabulary_size=len(record.get('vocabulary', [])),
        entity_words=len(model.entity_words),
        parameter_count=sum(p.numel() for p in model.parameters()),
    )
    return model, info


def _rate(n, d):
    return n / d if d else None


def _flag(record, name):
    value = record.get(name)
    return value is True


def _bucket(rows):
    gold_rows = [row for row in rows if row.get('gold_relation') is not None]
    total_gold = len(gold_rows)

    def count(name):
        return sum(1 for row in gold_rows if _flag(row, name))

    return dict(
        total=len(rows),
        gold_defined=total_gold,
        parser_structural_exact=count('parser_structural_exact'),
        parser_structural_rate=_rate(count('parser_structural_exact'), total_gold),
        parser_structural_relation_exact=count('parser_structural_relation_exact'),
        parser_structural_relation_rate=_rate(
            count('parser_structural_relation_exact'), total_gold),
        parser_structural_constraints_exact=count('parser_structural_constraints_exact'),
        parser_structural_constraints_rate=_rate(
            count('parser_structural_constraints_exact'), total_gold),
        parser_structural_arguments_exact=count('parser_structural_arguments_exact'),
        parser_structural_arguments_rate=_rate(
            count('parser_structural_arguments_exact'), total_gold),
        parser_entity_mask_exact=count('parser_entity_mask_exact'),
        parser_entity_mask_rate=_rate(
            count('parser_entity_mask_exact'), total_gold),
        parser_raw_exact=count('parser_raw_exact'),
        parser_raw_rate=_rate(count('parser_raw_exact'), total_gold),
        parser_anchor_exact=count('parser_anchor_exact'),
        parser_anchor_rate=_rate(count('parser_anchor_exact'), total_gold),
        greedy_parse_exact=count('greedy_parse_exact'),
        greedy_parse_rate=_rate(count('greedy_parse_exact'), total_gold),
        greedy_relation_exact=count('greedy_relation_exact'),
        greedy_relation_rate=_rate(count('greedy_relation_exact'), total_gold),
        greedy_lexeme_preserved=count('greedy_lexeme_preserved'),
        greedy_lexeme_rate=_rate(count('greedy_lexeme_preserved'), total_gold),
        greedy_exact_text=count('greedy_exact_text'),
        greedy_exact_text_rate=_rate(count('greedy_exact_text'), total_gold),
        beam_exact_any=count('beam_exact_any'),
        beam_exact_rate=_rate(count('beam_exact_any'), total_gold),
        beam_relation_exact_any=count('beam_relation_exact_any'),
        beam_relation_rate=_rate(count('beam_relation_exact_any'), total_gold),
        beam_lexeme_verified_any=count('beam_lexeme_verified_any'),
        beam_lexeme_rate=_rate(count('beam_lexeme_verified_any'), total_gold),
        forced_commit=sum(1 for row in rows if row.get('forced_commit')),
        abstain_supported=sum(
            1 for row in rows if row.get('abstain_supported') is True),
    )


@torch.no_grad()
def evaluate_cases(active, anchor, cases, pairs, width=16, max_len=32):
    active.eval()
    anchor.eval()
    records = []
    structural_keys = {}
    for case in cases:
        text = case['text']
        gold = case['gold']
        predictions = {
            variant: parse_variant(active, text, variant)
            for variant in VARIANTS
        }
        anchor_pred = anchor.parse_factors(text)
        primary = predictions['structural']
        structural_keys[case['id']] = semantic_key(primary)
        record = dict(
            id=case['id'], category=case['category'], text=text,
            gold_text=(gold['text'] if gold is not None else None),
            gold_relation=(gold['relation'] if gold is not None else None),
            expected_verb=case.get('expected_verb'),
            pair_id=case.get('pair_id'), contrast=case.get('contrast'),
            contract_expected=case.get('contract_expected', True),
            note=case.get('note', ''),
            predictions={variant: _summary(predictions[variant])
                         for variant in VARIANTS},
            anchor_prediction=_summary(anchor_pred),
            parser_structural_relation=primary['relation'],
            parser_structural_relation_exact=(
                primary['relation'] == gold['relation'] if gold else None),
            parser_structural_exact=(
                semantic_key(primary) == semantic_key(gold) if gold else None),
            parser_structural_constraints_exact=(
                constraint_values(primary) == constraint_values(gold)
                if gold else None),
            parser_structural_arguments_exact=(
                all(primary[role] == gold[role] for role in ROLES)
                if gold else None),
            parser_entity_mask_exact=(
                semantic_key(predictions['entity_mask']) == semantic_key(gold)
                if gold else None),
            parser_raw_exact=(
                semantic_key(predictions['raw_no_mask']) == semantic_key(gold)
                if gold else None),
            parser_anchor_exact=(
                semantic_key(anchor_pred) == semantic_key(gold) if gold else None),
        )
        if gold is not None:
            greedy_tokens = realize_semantic(active, gold)
            greedy_text = ' '.join(greedy_tokens)
            greedy_pred = (parse_variant(anchor, greedy_text, 'structural')
                           if greedy_text else None)
            greedy_exact = (
                bool(greedy_pred)
                and semantic_key(greedy_pred) == semantic_key(gold))
            greedy_relation_exact = (
                bool(greedy_pred)
                and greedy_pred['relation'] == gold['relation'])
            greedy_lexeme = (
                bool(case.get('expected_verb'))
                and case['expected_verb'] in greedy_tokens)
            greedy_exact_text = greedy_tokens == tokenize(gold['text'])
            beam_eval = []
            for candidate in beam_realize132(active, gold, width=width,
                                             max_len=max_len):
                ctext = candidate['text']
                cpred = (parse_variant(anchor, ctext, 'structural')
                         if ctext else None)
                cexact = (
                    bool(cpred)
                    and semantic_key(cpred) == semantic_key(gold))
                crelation = (
                    bool(cpred) and cpred['relation'] == gold['relation'])
                clexeme = (
                    bool(case.get('expected_verb'))
                    and case['expected_verb'] in candidate['tokens'])
                beam_eval.append(dict(
                    text=ctext, exact=cexact, relation_exact=crelation,
                    lexeme_preserved=clexeme,
                    exact_text=candidate['tokens'] == tokenize(gold['text'])))
            top_beam = beam_eval[0] if beam_eval else None
            record.update(dict(
                greedy_text=greedy_text,
                greedy_prediction=_summary(greedy_pred) if greedy_pred else None,
                greedy_parse_exact=greedy_exact,
                greedy_relation_exact=greedy_relation_exact,
                greedy_lexeme_preserved=greedy_lexeme,
                greedy_exact_text=greedy_exact_text,
                top_beam_text=(top_beam['text'] if top_beam else None),
                top_beam_exact=bool(top_beam and top_beam['exact']),
                top_beam_relation_exact=bool(
                    top_beam and top_beam['relation_exact']),
                beam_exact_any=any(item['exact'] for item in beam_eval),
                beam_relation_exact_any=any(
                    item['relation_exact'] for item in beam_eval),
                beam_lexeme_verified_any=any(
                    item['exact'] and item['lexeme_preserved']
                    for item in beam_eval),
                forced_commit=False,
                abstain_supported=False,
            ))
        else:
            forced_tokens = realize_semantic(active, primary) \
                if primary is not None else []
            forced_text = ' '.join(forced_tokens)
            record.update(dict(
                greedy_text=forced_text,
                greedy_prediction=_summary(primary) if primary else None,
                forced_commit=True,
                forced_relation=(primary['relation'] if primary else None),
                abstain_supported=False,
            ))
        records.append(record)

    by_id = {row['id']: row for row in records}
    pair_rows = []
    for pair in pairs:
        left = by_id[pair['left_id']]
        right = by_id[pair['right_id']]
        pair_rows.append(dict(
            label=pair['label'], contrast=pair['contrast'],
            left_id=pair['left_id'], right_id=pair['right_id'],
            left_relation=pair['left_relation'],
            right_relation=pair['right_relation'],
            left_parser_structural_exact=left['parser_structural_exact'],
            right_parser_structural_exact=right['parser_structural_exact'],
            parser_structural_both_exact=bool(
                left['parser_structural_exact']
                and right['parser_structural_exact']),
            parser_structural_both_relation_exact=bool(
                left['parser_structural_relation_exact']
                and right['parser_structural_relation_exact']),
            parser_structural_distinct=bool(
                structural_keys[pair['left_id']]
                != structural_keys[pair['right_id']]),
            left_greedy_text=left['greedy_text'],
            right_greedy_text=right['greedy_text'],
            greedy_both_relation_exact=bool(
                left['greedy_relation_exact']
                and right['greedy_relation_exact']),
            greedy_both_lexeme_preserved=bool(
                left['greedy_lexeme_preserved']
                and right['greedy_lexeme_preserved']),
            beam_both_relation_exact=bool(
                left['beam_relation_exact_any']
                and right['beam_relation_exact_any']),
            beam_both_lexeme_verified=bool(
                left['beam_lexeme_verified_any']
                and right['beam_lexeme_verified_any']),
        ))

    categories = sorted({row['category'] for row in records})
    by_category = {
        category: _bucket([row for row in records
                           if row['category'] == category])
        for category in categories
    }
    contract_rows = [row for row in records
                     if row.get('gold_relation') is not None]
    gold_relations = sorted({row['gold_relation'] for row in contract_rows})
    by_relation = {
        relation: _bucket([row for row in contract_rows
                           if row['gold_relation'] == relation])
        for relation in gold_relations
    }
    out_rows = [row for row in records if row.get('gold_relation') is None]
    return dict(
        cases=len(records),
        pair_total=len(pair_rows),
        categories=categories,
        by_category=by_category,
        by_relation=by_relation,
        overall_contract=_bucket(contract_rows),
        out_of_contract=dict(
            total=len(out_rows),
            forced_commit=sum(1 for row in out_rows if row.get('forced_commit')),
            abstain_supported=sum(
                1 for row in out_rows if row.get('abstain_supported') is True),
        ),
        pairs=pair_rows,
        records=records,
    )


def write_human_audit(folder, records):
    fieldnames = [
        'category', 'id', 'relation', 'contract_case', 'gold_text',
        'gold_verb', 'predicted_relation', 'generated_text',
        'greedy_parse_exact', 'greedy_relation_exact',
        'greedy_lexeme_preserved', 'greedy_exact_text',
        'human_semantic_preserved', 'human_notes',
    ]
    path = Path(folder) / 'semantic-preservation-human-audit.csv'
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for row in records:
            relation = (row.get('gold_relation') or
                        ('@ambiguous' if row['category'].startswith('ambiguity')
                         else '@multi_relation' if row['category'].startswith('multi_relation')
                         else ''))
            predicted = (row.get('parser_structural_relation')
                         if row.get('gold_relation') is not None
                         else row.get('forced_relation'))
            def text_value(value):
                return '' if value is None else value
            writer.writerow(dict(
                category=row['category'], id=row['id'], relation=relation,
                contract_case=row.get('gold_relation') is not None,
                gold_text=text_value(row.get('gold_text') or row.get('text')),
                gold_verb=text_value(row.get('expected_verb')),
                predicted_relation=text_value(predicted),
                generated_text=text_value(row.get('greedy_text')),
                greedy_parse_exact=text_value(row.get('greedy_parse_exact')),
                greedy_relation_exact=text_value(row.get('greedy_relation_exact')),
                greedy_lexeme_preserved=text_value(
                    row.get('greedy_lexeme_preserved')),
                greedy_exact_text=text_value(row.get('greedy_exact_text')),
                human_semantic_preserved='', human_notes=''))
