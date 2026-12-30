"""NEXUS-132 Semantic Contract v3 prepared splits, pair checks and seal."""

from collections import Counter

from corpus091r3 import sha, write
import corpus132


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
    expected = len(corpus132.STUDY_PAIR_GROUPS) * corpus132.PAIRS_PER_GROUP
    if len(groups) != expected:
        raise ValueError(f'Expected {expected} pairs, found {len(groups)}')
    return len(groups)


def _summary(rows, study_combos):
    return dict(
        cases=len(rows),
        novel_combos=sum(1 for row in rows
                         if corpus132.combo(row) not in study_combos),
        polarity_pairs=sum(1 for row in rows if row.get('pair_id') is not None) // 2,
        relations=dict(Counter(row['relation'] for row in rows)),
        intents=dict(Counter(row['intent'] for row in rows)),
        structures=dict(Counter(row['structure'] for row in rows)),
        polarities=dict(Counter(row['polarity'] for row in rows)),
        attributes=dict(Counter(attr for row in rows
                                for attr in (row.get('constraints') or {}))),
    )


def prepare(folder):
    folder.mkdir()
    splits = corpus132.build()
    held_out = corpus132.HELD_OUT
    study_combos = {corpus132.combo(row) for row in splits['study']}
    if held_out in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if held_out not in {corpus132.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
    if held_out not in {corpus132.combo(row) for row in splits['development']}:
        raise ValueError('Held-out combination missing from development')
    for name in ('study', 'development', 'exam'):
        relations = {row['relation'] for row in splits[name]}
        if relations != set(corpus132.RELATIONS):
            raise ValueError(f'{name} does not cover every contract-v3 relation')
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
            **_summary(rows, study_combos),
        )
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(held_out),
        pair_count=pair_count,
        constraint_attributes=list(corpus132.CONSTRAINT_ATTRIBUTES),
        contract=dict(
            version='v3',
            relations=list(corpus132.RELATIONS),
            relation_groups=dict(corpus132.RELATION_GROUPS),
            verbs={key: {form: list(values) for form, values in item.items()}
                   for key, item in corpus132.VERBS.items()},
            template_count=len(corpus132.TEMPLATES),
            held_out_templates=list(corpus132.HELD_OUT_TEMPLATES),
            note=('Contract v3 separates eight fine-grained relations and '
                  'expresses the relation through the predicate verb in every '
                  'template; v2 verbless templates are intentionally absent.'),
        ),
        provenance=(
            'NEXUS-132 Semantic Contract v3 fresh corpus. Relation labels are '
            'learned from study; dev/exam use disjoint role, constraint and '
            'quantity vocabularies and exclude all earlier surfaces in this '
            'split. Held-out combination is '
            '(@ask_owner, @enclosure, @which_entity, @negative).'
        ),
        independent_human='PENDING: generated audit CSV requires human labels',
    ))
