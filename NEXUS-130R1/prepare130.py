"""NEXUS-130R1 fresh prepared split builder.

NEXUS-130 failed because the fixed NEXUS-116R1 builder requires 8 fresh rows per
template, and template 6's finite development/exam surface pool was exhausted by
NEXUS-115, NEXUS-116 and NEXUS-116R1 splits. This builder excludes all prior
prepared surfaces and takes up to 8 unused rows per template; exhausted
templates are recorded and skipped (template 6 only) rather than failing.
"""

from collections import Counter
from pathlib import Path
import json

from corpus091r3 import sha, write
import corpus115
from lessons115 import _check_pairs


PER_TEMPLATE = 8


def _load_prior(prepared_dirs):
    study = None
    excluded = set()
    used_dirs = []
    for prepared in prepared_dirs:
        if prepared is None:
            continue
        prepared = Path(prepared)
        if not prepared.is_dir():
            continue
        used_dirs.append(str(prepared))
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
    return study, excluded, used_dirs


def _fresh_rows(split, count_per_template, seed, excluded):
    rows = []
    used = set(excluded)
    per_template = {}
    for template_index in range(len(corpus115.TEMPLATES)):
        candidates = corpus115._all_rows_for_template(split, template_index, seed)
        added = 0
        skipped = 0
        for candidate in candidates:
            if candidate['text'] in used:
                skipped += 1
                continue
            used.add(candidate['text'])
            rows.append(candidate)
            added += 1
            if added == count_per_template:
                break
        per_template[str(template_index)] = dict(
            added=added, skipped=skipped, candidates=len(candidates))
    return rows, used, per_template


def prepare130(folder, prepared_dirs=()):
    folder = Path(folder)
    folder.mkdir()
    study, excluded, prior_dirs = _load_prior(prepared_dirs)
    held_out = corpus115.HELD_OUT
    study_combos = {corpus115.combo(row) for row in study}
    if held_out in study_combos:
        raise ValueError('Held-out combination leaked into study')
    pair_count = _check_pairs(study)
    development, used, dev_templates = _fresh_rows(
        'development', PER_TEMPLATE, 116302, excluded)
    exam, _, exam_templates = _fresh_rows(
        'exam', PER_TEMPLATE, 116303, used | {row['text'] for row in development})
    if held_out not in {corpus115.combo(row) for row in development}:
        raise ValueError('Held-out combination missing from development')
    if held_out not in {corpus115.combo(row) for row in exam}:
        raise ValueError('Held-out combination missing from exam')
    surfaces = {
        name: {tuple(row['text'].casefold().split()) for row in rows}
        for name, rows in (('study', study), ('development', development), ('exam', exam))
    }
    names = list(surfaces)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            if surfaces[left] & surfaces[right]:
                raise ValueError(f'Surface overlap between {left} and {right}')
    splits = dict(study=study, development=development, exam=exam)
    paths = {}
    for name, rows in splits.items():
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(
            sha256=sha(dest),
            cases=len(rows),
            novel_combos=sum(1 for row in rows
                             if corpus115.combo(row) not in study_combos),
            polarity_pairs=pair_count if name == 'study' else 0,
            predicate_classes=dict(Counter(row.get('predicate_class', 'unknown')
                                           for row in rows)),
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)),
            polarities=dict(Counter(row['polarity'] for row in rows)),
            attributes=dict(Counter(attr for row in rows
                                    for attr in (row.get('constraints') or {}))),
        )
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(held_out),
        pair_count=pair_count,
        constraint_attributes=list(corpus115.CONSTRAINT_ATTRIBUTES),
        source_prepared=[str(x) if x is not None else None for x in prior_dirs],
        per_template=dict(development=dev_templates, exam=exam_templates),
        skipped_templates=dict(
            development=[k for k, v in dev_templates.items() if v['added'] == 0],
            exam=[k for k, v in exam_templates.items() if v['added'] == 0]),
        provenance=(
            'NEXUS-130R1 fresh evaluation split. Excludes prior NEXUS-115, '
            'NEXUS-116 and NEXUS-116R1 prepared surfaces. Template 6 surface '
            'pool was exhausted by prior splits; it is skipped and recorded, '
            'all other templates supply up to 8 fresh rows.'
        ),
        independent_human='UNAVAILABLE',
    ))
