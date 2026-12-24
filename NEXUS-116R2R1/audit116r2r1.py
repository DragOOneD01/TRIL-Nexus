"""NEXUS-116R2R1 fixed audit runner (fixes duplicate row_index kwarg)."""

import csv
import json

import audit116r2 as _base


def run_audit(model, rows, study_combos, source_run, width, folder):
    strict = dict(seen=0, novel=0, seen_total=0, novel_total=0)
    schema = dict(seen=0, novel=0, seen_total=0, novel_total=0)
    strict_rejected_schema_ok = dict(seen=0, novel=0)
    novel_items, seen_rejected_items, seen_faithful_items = [], [], []
    details = []
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    for index, row in enumerate(rows):
        novel = tuple(row[k] for k in factor_keys) not in study_combos
        result = _base.evaluate_row(model, row, width)
        details.append(dict(row_index=index, text=row['text'], novel=novel, **result))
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
            novel_items.append(_base._item(row, result, 'novel', len(novel_items)))
        elif not result['strict_faithful']:
            seen_rejected_items.append(_base._item(
                row, result, 'seen-rejected', len(seen_rejected_items)))
        else:
            seen_faithful_items.append(_base._item(
                row, result, 'seen-faithful', len(seen_faithful_items)))
    for bucket in (strict, schema):
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    novel_failures = [item for item in novel_items if not item['strict_faithful']]
    failure_details = []
    row_by_text = {row['text']: index for index, row in enumerate(rows)}
    for item in novel_failures:
        index = row_by_text[item['gold_text']]
        detail = details[index]
        failure_details.append(dict(item=item, candidates=detail['candidates']))
    contrast = _base.run_contrasts()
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
    return dict(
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
