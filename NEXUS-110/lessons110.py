"""NEXUS-110 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus110


def _check_pairs(study):
    groups = {}
    for row in study:
        pair_id = row.get('pair_id')
        if pair_id is not None:
            groups.setdefault(pair_id, []).append(row)
    if not groups:
        raise ValueError('No counterfactual pairs in study')
    positive_count = 0
    for pair_id, rows in sorted(groups.items()):
        if len(rows) != 2:
            raise ValueError(f'Pair {pair_id} does not have two rows')
        left, right = rows
        keys = ('intent', 'relation', 'structure', 'owner', 'item', 'quantity')
        if any(left[key] != right[key] for key in keys):
            raise ValueError(f'Pair {pair_id} changes more than polarity')
        if {left['polarity'], right['polarity']} != {'@positive', '@negative'}:
            raise ValueError(f'Pair {pair_id} polarity mismatch')
        positive_count += 1
    expected = len(corpus110.PAIR_TEMPLATE_INDICES) * corpus110.PAIRS_PER_GROUP
    if positive_count != expected:
        raise ValueError(f'Expected {expected} pairs, found {positive_count}')
    return positive_count


def prepare(folder):
    folder.mkdir()
    splits = corpus110.build()
    study_combos = {corpus110.combo(row) for row in splits['study']}
    if corpus110.HELD_OUT in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if corpus110.HELD_OUT not in {corpus110.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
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
                             if corpus110.combo(row) not in study_combos),
            polarity_pairs=pair_count if name == 'study' else 0,
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)),
            polarities=dict(Counter(row['polarity'] for row in rows)),
        )
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(corpus110.HELD_OUT),
        pair_count=pair_count,
        provenance=(
            'NEXUS-110 balanced compositional-factorial corpus; 15/16 combinations '
            'in study at 24 rows/template; 168 matched positive/negative counterfactual '
            'pairs; held-out combination '
            f'{corpus110.HELD_OUT}; unseen owner/item/quantity vocab in dev/exam'
        ),
        independent_human='UNAVAILABLE',
    ))
