"""NEXUS-116R1 fresh evaluation split for decomposed faithful realization."""

from pathlib import Path
import json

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


def build(prepared_dirs=()):
    study = None
    excluded = set()
    for prepared in prepared_dirs:
        if prepared is None:
            continue
        prepared = Path(prepared)
        for name in ('study', 'development', 'exam'):
            path = prepared / f'{name}.json'
            if not path.is_file():
                continue
            with path.open(encoding='utf-8') as stream:
                rows = json.load(stream)
            if name == 'study' and study is None:
                study = rows
            excluded.update(row['text'] for row in rows)
    if study is None:
        study = corpus115._study_rows()
        excluded.update(row['text'] for row in study)
    development, used = _fresh_rows('development', PER_TEMPLATE, 116302, excluded)
    exam, _ = _fresh_rows('exam', PER_TEMPLATE, 116303, used)
    return dict(study=study, development=development, exam=exam)
