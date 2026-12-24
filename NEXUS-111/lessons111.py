"""NEXUS-111 prepared splits and seal checks."""

from collections import Counter

from corpus091r3 import sha, write
import corpus110
import corpus111
from lessons110 import _check_pairs


def prepare(folder):
    folder.mkdir()
    splits = corpus111.build()
    study_combos = {corpus111.combo(row) for row in splits['study']}
    if corpus111.HELD_OUT in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if corpus111.HELD_OUT not in {corpus111.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if corpus111.HELD_OUT not in {corpus111.combo(row) for row in splits['development']}:
        raise ValueError('Held-out combination missing from development')
    pair_count = _check_pairs(splits['study'])
    expected_pairs = len(corpus110.PAIR_TEMPLATE_INDICES) * corpus110.PAIRS_PER_GROUP
    if pair_count != expected_pairs:
        raise ValueError(f'Expected {expected_pairs} study pairs, found {pair_count}')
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
                             if corpus111.combo(row) not in study_combos),
            polarity_pairs=pair_count if name == 'study' else 0,
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)),
            polarities=dict(Counter(row['polarity'] for row in rows)),
        )
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(corpus111.HELD_OUT),
        pair_count=pair_count,
        provenance=(
            'NEXUS-111 staged parse->reverse corpus. Study reuses the balanced '
            'NEXUS-110 15-template/168-pair study read-only. Development and '
            'exam use fresh disjoint vocabularies (quantities 17-24) because the '
            'NEXUS-110 exam was already opened. Held-out combination '
            f'{corpus111.HELD_OUT}.'
        ),
        independent_human='UNAVAILABLE',
    ))
