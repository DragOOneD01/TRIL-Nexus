"""NEXUS-116 fresh evaluation split for conservative mutual parser/reverse learning."""

from pathlib import Path

import corpus115

PER_TEMPLATE = 8


def _fresh_rows(split, count_per_template, seed, excluded_surfaces):
    rows = []
    used = set(excluded_surfaces)
    for template_index in range(len(corpus115.TEMPLATES)):
        candidates = corpus115._all_rows_for_template(split, template_index, seed)
        added = 0
        for candidate in candidates:
            if candidate['text'] in used:
                continue
            used.add(candidate['text'])
            rows.append(candidate)
            added += 1
            if added == count_per_template:
                break
        if added != count_per_template:
            raise ValueError(f'Not enough {split} rows for template {template_index}')
    return rows, used


def build(source_prepared=None):
    study = None
    excluded = set()
    if source_prepared is not None:
        source_prepared = Path(source_prepared)
        for name in ('study', 'development', 'exam'):
            path = source_prepared / f'{name}.json'
            if not path.is_file():
                continue
            import json
            with path.open(encoding='utf-8') as stream:
                rows = json.load(stream)
            if name == 'study':
                study = rows
            excluded.update(row['text'] for row in rows)
    if study is None:
        study = corpus115._study_rows()
        excluded.update(row['text'] for row in study)
    development, used = _fresh_rows('development', PER_TEMPLATE, 116102, excluded)
    exam, _ = _fresh_rows('exam', PER_TEMPLATE, 116103, used)
    return dict(study=study, development=development, exam=exam)
