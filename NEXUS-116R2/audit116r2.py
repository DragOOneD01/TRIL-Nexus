"""NEXUS-116R2 evaluation-only audit: strict metric, independent schema oracle, human sheet."""

import csv
import json

from corpus115 import (EVAL_VERBS, NO_VERB_TEMPLATES, STUDY_VERBS, TEMPLATES,
                       THIRD_TEMPLATES)
from model113 import constraint_values, semantic_key, tokenize
from epistemic114r1 import frame_mismatch
from realizer116 import composed_candidates


def _allowed_verbs(relation, template_index):
    if template_index in NO_VERB_TEMPLATES:
        return ('',)
    form = 'third' if template_index in THIRD_TEMPLATES else 'base'
    return tuple(dict.fromkeys((*STUDY_VERBS[relation][form],
                                *EVAL_VERBS[relation][form])))


def allowed_surfaces(row):
    """Independent authored schema oracle for this synthetic benchmark only."""
    values = constraint_values(row)
    allowed = set()
    for index, (relation, intent, structure, polarity, pattern, colored) in enumerate(TEMPLATES):
        if (relation, intent, structure, polarity) != (
                row['relation'], row['intent'], row['structure'], row['polarity']):
            continue
        if structure == '@which_entity':
            has_color = values.get('@color') is not None
            if bool(colored) != has_color:
                continue
        elif colored:
            continue
        owner = row.get('owner', '@none')
        item = row.get('item', '')
        quantity = row.get('quantity', '')
        owner = '' if owner == '@none' else owner
        item = '' if item == '@none' else item
        quantity = '' if quantity == '@none' else quantity
        type_token = values.get('@type') or ''
        color_token = values.get('@color') or ''
        for verb in _allowed_verbs(relation, index):
            text = pattern.format(owner=owner, item=item, qty=quantity,
                                  verb=verb, type=type_token,
                                  color=color_token).lower()
            allowed.add(tuple(tokenize(text)))
    return allowed


def schema_faithful(row, text):
    return tuple(tokenize(text)) in allowed_surfaces(row)


def contrast_cases():
    def row(text, intent, relation, structure, polarity, owner, item, quantity,
            constraints=None):
        return dict(text=text, intent=intent, relation=relation, structure=structure,
                    polarity=polarity, owner=owner, item=item, quantity=quantity,
                    constraints=dict(constraints or {}))

    base = row('alice has 3 apples.', '@statement', '@possession',
               '@subject_verb_object', '@positive', 'alice', 'apples', '3')
    which_person = row('which person has 3 apples?', '@ask_owner', '@possession',
                       '@which_entity', '@positive', '@none', 'apples', '3',
                       {'@type': 'person'})
    which_box = row('which red box contains 3 apples?', '@ask_owner', '@containment',
                    '@which_entity', '@positive', '@none', 'apples', '3',
                    {'@type': 'box', '@color': 'red'})
    return [
        dict(id='synonym_owns_accept', row=base, candidate='alice owns 3 apples.', expected=True),
        dict(id='synonym_possesses_accept', row=base, candidate='alice possesses 3 apples.', expected=True),
        dict(id='synonym_wants_reject', row=base, candidate='alice wants 3 apples.', expected=False),
        dict(id='quantity_4_reject', row=base, candidate='alice has 4 apples.', expected=False),
        dict(id='negation_reject', row=base, candidate='alice does not have 3 apples.', expected=False),
        dict(id='owner_bob_reject', row=base, candidate='bob has 3 apples.', expected=False),
        dict(id='item_books_reject', row=base, candidate='alice has 3 books.', expected=False),
        dict(id='relation_reject', row=base, candidate='the box contains 3 apples.', expected=False),
        dict(id='extra_clause_reject', row=base, candidate='alice has 3 apples in the box.', expected=False),
        dict(id='word_order_reject', row=base, candidate='3 apples has alice.', expected=False),
        dict(id='which_owns_accept', row=which_person, candidate='which person owns 3 apples?', expected=True),
        dict(id='which_wants_reject', row=which_person, candidate='which person wants 3 apples?', expected=False),
        dict(id='which_worker_reject', row=which_person, candidate='which worker has 3 apples?', expected=False),
        dict(id='which_qty_reject', row=which_person, candidate='which person has 4 apples?', expected=False),
        dict(id='which_neg_reject', row=which_person, candidate='which person does not have 3 apples?', expected=False),
        dict(id='which_holds_accept', row=which_box, candidate='which red box holds 3 apples?', expected=True),
        dict(id='which_stores_accept', row=which_box, candidate='which red box stores 3 apples?', expected=True),
        dict(id='which_enclose_reject', row=which_box, candidate='which red box encloses 3 apples?', expected=False),
        dict(id='which_blue_reject', row=which_box, candidate='which blue box contains 3 apples?', expected=False),
        dict(id='which_bag_reject', row=which_box, candidate='which red bag contains 3 apples?', expected=False),
    ]


def run_contrasts():
    results = []
    for case in contrast_cases():
        observed = schema_faithful(case['row'], case['candidate'])
        results.append(dict(id=case['id'], candidate=case['candidate'],
                            expected=case['expected'], observed=observed,
                            passed=observed == case['expected']))
    return dict(total=len(results), passed=sum(1 for r in results if r['passed']),
                failed=sum(1 for r in results if not r['passed']), results=results)


def evaluate_row(model, row, width):
    candidates = composed_candidates(model, row, width=width)
    evaluated = []
    for candidate in candidates:
        text = candidate['text']
        pred = model.parse_factors(text) if text else None
        exact = bool(pred) and semantic_key(pred) == semantic_key(row)
        mismatch = frame_mismatch(row['text'], text, row) if text else 999
        evaluated.append(dict(
            text=text, score=candidate['score'], path=candidate['path'],
            exact=exact, frame_mismatch=mismatch,
            strict_faithful=(exact and mismatch <= 1),
            parser_prediction=({key: pred.get(key) for key in
                                ('intent', 'relation', 'structure', 'polarity',
                                 'owner', 'item', 'quantity')}
                               | {'constraints': constraint_values(pred)})
            if pred else None))
    strict_candidate = next((item for item in evaluated
                             if item['strict_faithful']), None)
    exact_candidate = next((item for item in evaluated if item['exact']), None)
    top_candidate = evaluated[0] if evaluated else None
    chosen = strict_candidate or exact_candidate or top_candidate
    if chosen is not None:
        chosen = dict(chosen, schema_faithful=schema_faithful(row, chosen['text']))
    return dict(
        candidates=evaluated,
        chosen=chosen,
        strict_faithful=strict_candidate is not None,
        parser_exact=exact_candidate is not None,
        schema_faithful=bool(chosen and chosen['schema_faithful']))


def _item(row, result, group, index):
    chosen = result['chosen'] or {}
    return dict(
        audit_id=f'{group}-{index:02d}',
        group=group,
        gold_text=row['text'],
        gold={key: row.get(key) for key in
              ('intent', 'relation', 'structure', 'polarity',
               'owner', 'item', 'quantity')},
        constraints=constraint_values(row),
        candidate_text=chosen.get('text'),
        candidate_path=chosen.get('path'),
        candidate_score=chosen.get('score'),
        parser_exact=result['parser_exact'],
        frame_mismatch=chosen.get('frame_mismatch'),
        strict_faithful=result['strict_faithful'],
        schema_faithful=result['schema_faithful'],
        schema_faithful_text_only=schema_faithful(row, chosen.get('text') or ''),
        human_label=None,
        human_notes='')


def run_audit(model, rows, study_combos, source_run, width, folder):
    strict = dict(seen=0, novel=0, seen_total=0, novel_total=0)
    schema = dict(seen=0, novel=0, seen_total=0, novel_total=0)
    strict_rejected_schema_ok = dict(seen=0, novel=0)
    novel_items, seen_rejected_items, seen_faithful_items = [], [], []
    details = []
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    for index, row in enumerate(rows):
        novel = tuple(row[k] for k in factor_keys) not in study_combos
        result = evaluate_row(model, row, width)
        result['row_index'] = index
        details.append(dict(row_index=index, text=row['text'],
                            novel=novel, **result))
        bucket_key = 'novel' if novel else 'seen'
        strict[bucket_key + '_total'] += 1
        schema[bucket_key + '_total'] += 1
        if result['strict_faithful']:
            strict[bucket_key] += 1
        if result['schema_faithful']:
            schema[bucket_key] += 1
        if not result['strict_faithful'] and result['schema_faithful']:
            strict_rejected_schema_ok[bucket_key] += 1
        if novel:
            novel_items.append(_item(row, result, 'novel', len(novel_items)))
        elif not result['strict_faithful']:
            seen_rejected_items.append(_item(row, result, 'seen-rejected',
                                             len(seen_rejected_items)))
        else:
            seen_faithful_items.append(_item(row, result, 'seen-faithful',
                                             len(seen_faithful_items)))
    for bucket in (strict, schema):
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    novel_failures = [item for item in novel_items if not item['strict_faithful']]
    failure_details = []
    for item in novel_failures:
        detail = next(d for d in details
                      if d['row_index'] == next(
                          idx for idx, row in enumerate(rows)
                          if row['text'] == item['gold_text']))
        failure_details.append(dict(item=item, candidates=detail['candidates']))
    contrast = run_contrasts()
    audit_items = [*novel_items, *seen_rejected_items]
    with (folder / 'human-audit.json').open('x', encoding='utf-8') as stream:
        json.dump(dict(
            instructions=('Review each candidate_text against gold_text/semantics. '
                          'Fill human_label with ACCEPT or REJECT and human_notes. '
                          'Do not use the neural parser as human oracle.'),
            items=audit_items), stream, indent=2)
    with (folder / 'human-audit.csv').open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            'audit_id', 'group', 'gold_text', 'candidate_text',
            'strict_faithful', 'schema_faithful', 'frame_mismatch',
            'human_label', 'human_notes'])
        writer.writeheader()
        for item in audit_items:
            writer.writerow({key: item[key] for key in writer.fieldnames})
    with (folder / 'audit-details.json').open('x', encoding='utf-8') as stream:
        json.dump(details, stream, indent=2)
    summary = dict(
        strict_metric_unchanged=strict,
        schema_oracle_metric=schema,
        strict_rejected_but_schema_ok=strict_rejected_schema_ok,
        contrast_suite=contrast,
        counts=dict(
            novel=len(novel_items),
            seen_rejected=len(seen_rejected_items),
            seen_faithful=len(seen_faithful_items),
            total_audit_items=len(audit_items),
            novel_failures=len(novel_failures)),
        expected_from_source=source_run.get('realization'),
        novel_items=novel_items,
        seen_rejected_items=seen_rejected_items,
        novel_failure_details=failure_details,
        human_audit_status='PENDING',
        human_audit_files=['human-audit.json', 'human-audit.csv'],
        audit_note=('Strict metric is the original frame mismatch <= 1 gate. '
                    'Schema oracle is an authored evaluation-only oracle for this synthetic corpus; '
                    'human audit remains pending and independent.'))
    return summary
