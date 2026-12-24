"""NEXUS-113R1 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus113r1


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
                'quantity', 'constraints')
        if any(left[key] != right[key] for key in keys):
            raise ValueError(f'Pair {pair_id} changes more than polarity')
        if {left['polarity'], right['polarity']} != {'@positive', '@negative'}:
            raise ValueError(f'Pair {pair_id} polarity mismatch')
    return len(groups)


def prepare(folder, split='original'):
    folder.mkdir()
    splits = corpus113r1.build(split)
    held_out = corpus113r1.HELD_OUT[split]
    study_combos = {corpus113r1.combo(row) for row in splits['study']}
    if held_out in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if held_out not in {corpus113r1.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if held_out not in {corpus113r1.combo(row) for row in splits['development']}:
        raise ValueError('Held-out combination missing from development')
    pair_count = _check_pairs(splits['study'])
    expected_pairs = len(corpus113r1.STUDY_PAIR_GROUPS[split]) * corpus113r1.PAIRS_PER_GROUP
    if pair_count != expected_pairs:
        raise ValueError(f'Expected {expected_pairs} pairs, found {pair_count}')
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
                             if corpus113r1.combo(row) not in study_combos),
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
        split=split,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(held_out),
        pair_count=pair_count,
        constraint_attributes=list(corpus113r1.CONSTRAINT_ATTRIBUTES),
        provenance=(
            'NEXUS-113R1 Semantic Contract v2 revision. '
            + ('Original NEXUS-113 factor split retained; fresh dev/exam '
               'vocabularies because the NEXUS-113 exam was opened.'
               if split == 'original' else
               'Shifted split includes all @which_entity factor combinations '
               'in study to remove the relation/which+negative confound; '
               'held out (@statement, @containment, @there_in, @negative). '
               'Fresh dev/exam vocabularies.')
            + ' Study uses 16 rows per non-singleton template and 16 polarity '
              'pairs per paired group; dev/exam have 20 templates x 8 rows.'
        ),
        independent_human='UNAVAILABLE',
    ))
