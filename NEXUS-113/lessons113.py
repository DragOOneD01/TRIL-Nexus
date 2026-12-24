"""NEXUS-113 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus113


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
        keys = ('intent', 'relation', 'structure', 'owner', 'item', 'quantity', 'constraints')
        if any(left[key] != right[key] for key in keys):
            raise ValueError(f'Pair {pair_id} changes more than polarity')
        if {left['polarity'], right['polarity']} != {'@positive', '@negative'}:
            raise ValueError(f'Pair {pair_id} polarity mismatch')
    expected = len(corpus113.STUDY_PAIR_GROUPS) * corpus113.PAIRS_PER_GROUP
    if len(groups) != expected:
        raise ValueError(f'Expected {expected} pairs, found {len(groups)}')
    return len(groups)


def prepare(folder):
    folder.mkdir()
    splits = corpus113.build()
    study_combos = {corpus113.combo(row) for row in splits['study']}
    if corpus113.HELD_OUT in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if corpus113.HELD_OUT not in {corpus113.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if corpus113.HELD_OUT not in {corpus113.combo(row) for row in splits['development']}:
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
    paths = {}
    for name, rows in splits.items():
        dest = folder / f'{name}.json'
        write(dest, rows)
        paths[name] = dict(
            sha256=sha(dest),
            cases=len(rows),
            novel_combos=sum(1 for row in rows
                             if corpus113.combo(row) not in study_combos),
            polarity_pairs=pair_count if name == 'study' else 0,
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
        held_out=list(corpus113.HELD_OUT),
        pair_count=pair_count,
        constraint_attributes=list(corpus113.CONSTRAINT_ATTRIBUTES),
        provenance=(
            'NEXUS-113 Semantic Contract v2 corpus. Generic queried-entity '
            'constraints (@type, @color) with copied values; @which_entity '
            'generalizes the old @which_container structure across possession '
            'and containment. Study has 18 templates / 288 rows, 128 matched '
            'polarity pairs, and excludes the held-out combination '
            f'{corpus113.HELD_OUT}. Dev/exam have 20 templates / 160 rows each '
            'with unseen lexical values and include the held-out combination.'
        ),
        independent_human='UNAVAILABLE',
    ))
