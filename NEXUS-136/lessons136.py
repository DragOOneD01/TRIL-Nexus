"""NEXUS-136 prepared splits, concept coverage checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus136


def _check_concept_rows(rows):
    if not rows:
        raise ValueError('No concept curriculum rows')
    for row in rows:
        if row['concept'] not in corpus136.CONCEPT_INDEX:
            raise ValueError(f"Unknown concept: {row['concept']}")
        if row['target'] not in corpus136.CONCEPT_INDEX:
            raise ValueError(f"Unknown concept target: {row['target']}")
        if row['relation'] not in corpus136.RELATION_INDEX:
            raise ValueError(f"Unknown relation: {row['relation']}")


def _summary(rows):
    sentences = [row for row in rows if row['kind'] == 'sentence']
    concepts = [row for row in rows if row['kind'] == 'concept']
    return dict(
        cases=len(rows),
        sentences=len(sentences),
        concept_facts=len(concepts),
        stages=dict(Counter(row['stage'] for row in rows)),
        actions=dict(Counter(row['action_concept'] for row in sentences)),
        objects=dict(Counter(row['item_concept'] for row in sentences)),
        attributes=dict(Counter(row['attribute_concept'] for row in sentences)),
        owners=dict(Counter(row['owner'] for row in sentences)),
        templates=dict(Counter(row['template'] for row in sentences)),
        quantity_present=sum(1 for row in sentences
                             if row.get('quantity') is not None),
    )


def prepare(folder):
    folder.mkdir()
    splits = corpus136.build()
    _check_concept_rows([row for row in splits['study']
                         if row['kind'] == 'concept'])
    study_surfaces = {row['text'] for row in splits['study']
                      if row['kind'] == 'sentence'}
    dev_surfaces = {row['text'] for row in splits['development']
                    if row['kind'] == 'sentence'}
    exam_surfaces = {row['text'] for row in splits['exam']
                     if row['kind'] == 'sentence'}
    if study_surfaces & dev_surfaces or study_surfaces & exam_surfaces \
            or dev_surfaces & exam_surfaces:
        raise ValueError('Surface overlap across NEXUS-136 sentence splits')
    held = set(corpus136.HELD_OUT_PAIRS)
    for split_name in ('development', 'exam'):
        pairs = {(row['attribute'], row['item']) for row in splits[split_name]
                 if row['kind'] == 'sentence'}
        if not pairs <= held:
            raise ValueError(f'{split_name} contains a non-held-out pair')
    study_pairs = {(row['attribute'], row['item']) for row in splits['study']
                   if row['kind'] == 'sentence'}
    if study_pairs & held:
        raise ValueError('Held-out attribute/item pair leaked into study')
    for name in ('study', 'development', 'exam'):
        sentence_rows = [row for row in splits[name]
                         if row['kind'] == 'sentence']
        if not sentence_rows:
            raise ValueError(f'{name} has no sentence rows')
    paths = {}
    for name, rows in splits.items():
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(sha256=sha(dest), **_summary(rows))
    write(folder / 'seal.json', dict(
        partitions=paths,
        held_out_pairs=[list(item) for item in corpus136.HELD_OUT_PAIRS],
        dev_pairs=[list(item) for item in corpus136.DEV_PAIRS],
        exam_pairs=[list(item) for item in corpus136.EXAM_PAIRS],
        concept_ids=list(corpus136.CONCEPT_IDS),
        relations=list(corpus136.RELATIONS),
        templates=list(corpus136.TEMPLATES),
        provenance=(
            'NEXUS-136 concept-grounded language acquisition corpus. Study '
            'contains concept facts and sentence/objective examples over all '
            'concepts but only a subset of attribute-item compositions; '
            'development and examination use disjoint held-out compositions of '
            'seen concepts. Gold expected objectives/answers/worlds are '
            'evaluation-only; runtime inference uses text and model memory.'
        ),
        independent_human='PENDING',
    ))
