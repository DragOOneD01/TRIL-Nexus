"""NEXUS-116 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus115
import corpus116
from lessons115 import _check_pairs


def prepare(folder, source_prepared=None):
    folder.mkdir()
    splits = corpus116.build(source_prepared)
    held_out = corpus115.HELD_OUT
    study_combos = {corpus115.combo(row) for row in splits['study']}
    if held_out in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if held_out not in {corpus115.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if held_out not in {corpus115.combo(row) for row in splits['development']}:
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
        predicate_split=dict(
            study_base_possession=corpus115.STUDY_VERBS['@possession']['base'],
            study_base_containment=corpus115.STUDY_VERBS['@containment']['base'],
            eval_third_possession=corpus115.EVAL_VERBS['@possession']['third'],
            eval_third_containment=corpus115.EVAL_VERBS['@containment']['third'],
            unseen_inflection='third-person forms whose base stems were seen only in study'),
        source_prepared=str(source_prepared) if source_prepared is not None else None,
        provenance=(
            'NEXUS-116 fresh evaluation split for mutual parser/reverse learning. '
            'Study is the NEXUS-115 open-predicate study read-only; fresh dev/exam '
            'surfaces exclude study and prior NEXUS-115 prepared surfaces. '
            'Shifted factor split holds out (@statement, @containment, @there_in, @negative).'
        ),
        independent_human='UNAVAILABLE',
    ))
