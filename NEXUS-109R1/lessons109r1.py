"""NEXUS-109R1 prepared splits and compositional checks."""

from collections import Counter

from corpus091r3 import sha, write
import corpus109r1


def prepare(folder):
    folder.mkdir()
    splits = corpus109r1.build()
    study_combos = {corpus109r1.combo(row) for row in splits['study']}
    if corpus109r1.HELD_OUT in study_combos:
        raise ValueError('Held-out combination leaked into study')
    if corpus109r1.HELD_OUT not in {corpus109r1.combo(row) for row in splits['exam']}:
        raise ValueError('Held-out combination missing from exam')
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
        paths[name] = dict(
            sha256=sha(dest), cases=len(rows),
            novel_combos=sum(1 for row in rows if corpus109r1.combo(row) not in study_combos),
            intents=dict(Counter(row['intent'] for row in rows)),
            relations=dict(Counter(row['relation'] for row in rows)),
            structures=dict(Counter(row['structure'] for row in rows)),
            polarities=dict(Counter(row['polarity'] for row in rows)))
    write(folder / 'seal.json', dict(
        partitions=paths,
        study_combos=[list(item) for item in sorted(study_combos)],
        held_out=list(corpus109r1.HELD_OUT),
        provenance=('NEXUS-109R1 balanced compositional-factorial corpus; all factor '
                    'values and 15/16 combinations in study; held-out combination '
                    f'{corpus109r1.HELD_OUT}; unseen owner/item/quantity vocab in dev/exam'),
        independent_human='UNAVAILABLE'))
