"""NEXUS-115 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus115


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
    expected = len(corpus115.STUDY_PAIR_GROUPS) * corpus115.PAIRS_PER_GROUP
    if len(groups) != expected:
        raise ValueError(f'Expected {expected} pairs, found {len(groups)}')
    return len(groups)


def prepare(folder):
    folder.mkdir()
    splits = corpus115.build()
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
            study_third_verbs=corpus115.STUDY_VERBS['@possession']['third'],
            study_third_containment=corpus115.STUDY_VERBS['@containment']['third'],
            study_base_possession=corpus115.STUDY_VERBS['@possession']['base'],
            study_base_containment=corpus115.STUDY_VERBS['@containment']['base'],
            eval_third_possession=corpus115.EVAL_VERBS['@possession']['third'],
            eval_third_containment=corpus115.EVAL_VERBS['@containment']['third'],
            unseen_inflection='third-person forms whose base stems were seen only in study'),
        provenance=(
            'NEXUS-115 open-predicate corpus. Role/constraint vocabularies are '
            'the study vocabularies in all splits so argument masking stays exact. '
            'Shifted factor split includes all @which_entity combinations in study '
            'and holds out (@statement, @containment, @there_in, @negative). '
            'Study contains seen third forms and base stems keep/store/house; '
            'dev/exam use unseen third forms keeps/stores/houses.'
        ),
        independent_human='UNAVAILABLE',
    ))
