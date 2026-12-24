"""NEXUS-107R1 prepared splits and seal checks."""

from collections import Counter

from corpus091r3 import sha, write
import corpus107r1


def prepare(folder):
    folder.mkdir()
    splits = corpus107r1.build()
    surfaces = {}
    for name, rows in splits.items():
        surfaces[name] = {tuple(row['text'].casefold().split()) for row in rows}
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
            sha256=sha(dest), cases=len(rows),
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)))
    write(folder / 'seal.json', dict(
        partitions=paths,
        provenance=('NEXUS-107R1 authored compositional relation corpus; '
                    'factorized intent/relation/structure + explicit copy/binding; '
                    'unseen owner/item/quantity vocabulary in dev/exam'),
        independent_human='UNAVAILABLE'))
