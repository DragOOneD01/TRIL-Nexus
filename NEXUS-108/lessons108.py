"""NEXUS-108 prepared splits, overlap and novel-combination checks."""

from collections import Counter

from corpus091r3 import sha, write
import corpus108


def prepare(folder):
    folder.mkdir()
    splits = corpus108.build()
    study_combos = {corpus108.combo(row) for row in splits['study']}
    surfaces = {name: {tuple(row['text'].casefold().split()) for row in rows}
                for name, rows in splits.items()}
    names = list(splits)
    for i, left in enumerate(names):
        for right in names[i + 1:]:
            if surfaces[left] & surfaces[right]:
                raise ValueError(f'Surface overlap between {left} and {right}')
    paths = {}
    for name, rows in splits.items():
        dest = folder / f'{name}.json'
        write(dest, rows)
        novel = sum(1 for row in rows if corpus108.combo(row) not in study_combos)
        paths[name] = dict(
            sha256=sha(dest), cases=len(rows), novel_combos=novel,
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)),
            polarities=dict(Counter(row['polarity'] for row in rows)))
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(combo) for combo in sorted(study_combos)],
        provenance=('NEXUS-108 harder authored relation corpus; polarity factor '
                    'added; negative containment factor combination held out from study; '
                    'unseen owner/item/quantity vocabularies in dev/exam'),
        independent_human='UNAVAILABLE'))
