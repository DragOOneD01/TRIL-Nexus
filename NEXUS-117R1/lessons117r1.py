"""NEXUS-117R1 prepared splits, hierarchy checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus117r1
from model113 import entity_vocabulary


def _check_pairs(study):
    groups = {}
    for row in study:
        pair_id = row.get('pair_id')
        if pair_id is not None:
            groups.setdefault(pair_id, []).append(row)
    if not groups:
        raise ValueError('No counterfactual pairs in study')
    for pair_id, rows in sorted(groups.items()):
        if len(rows) != 2:
            raise ValueError(f'Pair {pair_id} does not have two rows')
        left, right = rows
        keys = ('intent', 'relation', 'structure', 'owner', 'item',
                'quantity', 'constraints', 'type_category', 'item_category')
        if any(left[key] != right[key] for key in keys):
            raise ValueError(f'Pair {pair_id} changes more than polarity')
        if {left['polarity'], right['polarity']} != {'@positive', '@negative'}:
            raise ValueError(f'Pair {pair_id} polarity mismatch')
    expected = len(corpus117r1.STUDY_PAIR_GROUPS) * corpus117r1.PAIRS_PER_GROUP
    if len(groups) != expected:
        raise ValueError(f'Expected {expected} pairs, found {len(groups)}')
    return len(groups)


def _check_category_coverage(splits):
    required = {
        'type_category': set(corpus117r1.TYPE_CATEGORY_LABELS),
        'item_category': set(corpus117r1.ITEM_CATEGORY_LABELS),
    }
    for name in ('development', 'exam'):
        rows = splits[name]
        for field, expected in required.items():
            observed = {
                row.get(field, '@none' if field == 'type_category' else '@object')
                for row in rows
            }
            if observed != expected:
                raise ValueError(
                    f'{name} {field} coverage mismatch: '
                    f'expected {sorted(expected)}, found {sorted(observed)}')


def prepare(folder):
    folder.mkdir()
    splits = corpus117r1.build()
    held_out = corpus117r1.HELD_OUT
    _check_category_coverage(splits)
    study_combos = {corpus117r1.combo(row) for row in splits['study']}
    if held_out in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if held_out not in {corpus117r1.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if held_out not in {corpus117r1.combo(row) for row in splits['development']}:
        raise ValueError('Held-out combination missing from development')
    pair_count = _check_pairs(splits['study'])
    surfaces = {
        name: {tuple(row['text'].casefold().split()) for row in rows}
        for name, rows in splits.items()
    }
    names = list(splits)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            if surfaces[left] & surfaces[right]:
                raise ValueError(f'Surface overlap between {left} and {right}')
    study_vocab = set(entity_vocabulary(splits['study']))
    for name in ('development', 'exam'):
        missing = set(entity_vocabulary(splits[name])) - study_vocab
        if missing:
            raise ValueError(f'{name} has entity tokens absent from study: {sorted(missing)}')
    paths = {}
    for name, rows in splits.items():
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(
            sha256=sha(dest),
            cases=len(rows),
            novel_combos=sum(1 for row in rows
                             if corpus117r1.combo(row) not in study_combos),
            polarity_pairs=pair_count if name == 'study' else 0,
            predicate_classes=dict(Counter(row.get('predicate_class', 'unknown')
                                           for row in rows)),
            type_categories=dict(Counter(row.get('type_category', '@none')
                                         for row in rows)),
            item_categories=dict(Counter(row.get('item_category', '@object')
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
        constraint_attributes=list(corpus117r1.CONSTRAINT_ATTRIBUTES),
        type_categories=list(corpus117r1.TYPE_CATEGORY_LABELS),
        item_categories=list(corpus117r1.ITEM_CATEGORY_LABELS),
        type_category_map=dict(corpus117r1.TYPE_CATEGORY),
        item_category_map=dict(corpus117r1.ITEM_CATEGORY),
        provenance=(
            'NEXUS-117R1 hierarchical type curriculum. Same 20 factorized templates '
            'and held-out combination as NEXUS-115; expanded subtype vocabulary '
            'across containers/person/animal types and fruit/object items with '
            'auxiliary category supervision. Category-balanced development/exam '
            'sampling exercises every type and item category. Study covers all '
            'entity tokens used by dev/exam; surfaces disjoint across splits; '
            'no external LLM.'
        ),
        independent_human='UNAVAILABLE',
    ))
