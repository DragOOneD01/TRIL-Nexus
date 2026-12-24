"""Reproduce the fixed examination files in a fresh directory, without inference."""

import argparse
import json
from pathlib import Path
import random
import re
import string


WORD = re.compile(r"[A-Za-z0-9]+")
KEYBOARD = ('qwertyuiop', 'asdfghjkl', 'zxcvbnm')
PROFILES = (
    ((3, 'keyboard'),), ((3, 'missing'),), ((3, 'duplicated'),),
    ((3, 'transposition'),), ((3, 'digit'),), ((3, 'substitution'),),
    ((2, 'missing'), (3, 'transposition')), ((2, 'keyboard'), (3, 'digit')),
    ((1, 'duplicated'), (3, 'missing')), ((2, 'transposition'), (3, 'keyboard')),
    ((2, 'digit'), (3, 'substitution')), ((1, 'keyboard'), (3, 'duplicated')),
)


def perturb(text, plan, seed):
    """The perturbation functions receive character occurrences and a fixed seed."""
    rng = random.Random(seed)
    words = list(WORD.finditer(text))
    edits = []
    for slot, kind in plan:
        word = words[slot]
        clean = word.group()
        i = rng.randrange(1, len(clean) - 1)
        if kind == 'digit':
            i = len(clean) // 2
            noisy = clean[:i] + rng.choice(string.digits) + clean[i:]
        elif kind == 'duplicated':
            noisy = clean[:i] + clean[i] + clean[i:]
        elif kind == 'missing':
            noisy = clean[:i] + clean[i + 1:]
        elif kind == 'transposition':
            pairs = [j for j in range(len(clean) - 1) if clean[j] != clean[j + 1]]
            i = rng.choice(pairs)
            noisy = clean[:i] + clean[i + 1] + clean[i] + clean[i + 2:]
        else:
            if kind == 'keyboard':
                row = next(row for row in KEYBOARD if clean[i] in row)
                k = row.index(clean[i])
                pool = row[max(0, k - 1):k] + row[k + 1:k + 2]
            else:
                pool = string.ascii_lowercase.replace(clean[i], '')
            noisy = clean[:i] + rng.choice(pool) + clean[i + 1:]
        edits.append((word.start(), word.end(), clean, noisy))
    cursor = 0
    raw = ''
    references = []
    for start, end, clean, noisy in edits:
        raw += text[cursor:start]
        references.append(dict(span=[len(raw), len(raw) + len(noisy)], replacement=clean))
        raw += noisy
        cursor = end
    return raw + text[cursor:], references


def build():
    public = []
    private = []

    def add(id_, category, setup, text, operations=None, answer=None, *, edits=(), context=False,
            reload=False, owners=()):
        public.append(dict(id=id_, setup=setup, text=text, reload=reload))
        protected = [list(m.span()) for m in WORD.finditer(text)
                     if m.group().isdigit() or m.group().casefold() in owners]
        private.append(dict(id=id_, category=category, operations=operations, answer=answer,
                            edits=list(edits), context=context, protected=protected))

    scenes = (
        ('Sibel', 'red', 'apples'), ('Oren', 'yellow', 'books'), ('Veda', 'green', 'pears'),
        ('Neris', 'red', 'books'), ('Tavin', 'yellow', 'apples'), ('Isolde', 'green', 'books'),
        ('Belen', 'red', 'boxes'), ('Darian', 'yellow', 'books'), ('Emina', 'green', 'pears'),
        ('Faron', 'yellow', 'apples'), ('Hana', 'red', 'apples'), ('Ilyan', 'green', 'pears'),
        ('Jessa', 'red', 'books'), ('Kelan', 'green', 'pears'), ('Liora', 'yellow', 'books'),
        ('Marek', 'green', 'apples'), ('Noemi', 'yellow', 'books'), ('Oswin', 'red', 'boxes'),
    )
    for i, (owner, attribute, item) in enumerate(scenes):
        quantity = 18 + i * 2
        setup = [f'{owner} owns {quantity} {attribute} {item}.']
        initial = i % 4 == 2
        tail = f'did {owner} have initially' if initial else f'does {owner} have left'
        full = f'how many {attribute} {item} {tail}?'
        category = 'clean' if i < 6 else 'single' if i < 12 else 'multiple'
        context = i in (12, 14, 17)
        if initial:
            setup.append(f'{owner} receives 2 {attribute} {item}.')
        if i >= 12:
            setup.append(full)
        clean = f'how many {attribute} {item}?' if context else full
        text, edits = (clean, []) if i < 6 else perturb(clean, PROFILES[i - 6], 7301 + i)
        goal = dict(op='initial' if initial else 'current', owner=owner.casefold(), attribute=attribute, item=item)
        add(f'{category}-{i + 1:02}', category, setup, text, [goal], quantity, edits=edits,
            context=context, reload=i in (12, 17), owners=(owner.casefold(),))

    inventory = ['Nola owns 17 red books.', 'Nola owns 9 red boots.']
    add('ambiguous-01', 'ambiguous', inventory, 'how many red boons does Nola have left?', owners=('nola',))
    add('ambiguous-02', 'ambiguous', ['Pella owns 33 green pears.'],
        'How many green pears does Pela have left?', owners=('pella', 'pela'))
    add('ambiguous-03', 'ambiguous', ['Quill owns 31 yellow apples.'],
        'How many yellow apples does Quill have left after discarding 3.5?', owners=('quill',))
    add('ambiguous-04', 'ambiguous', ['Riona owns 27 red boxes.'],
        'excluding damaged stock, how many red boxes does Riona have left?', owners=('riona',))
    add('ambiguous-05', 'ambiguous', ['Seton owns 25 green pears.'],
        'How many red pears does Seton have left?', owners=('seton',))
    add('ambiguous-06', 'ambiguous', ['Tessa owns 16 red apples.'],
        'how many apples?', owners=('tessa',))
    warehouse = [dict(op='init', owner='warehouse', attribute='red', item='boxes', quantity=10),
                 dict(op='init', owner='warehouse', attribute='yellow', item='boxes', quantity=10),
                 dict(op='current', owner='warehouse', item='boxes')]
    original = 'In a warehouse are 10 boxes red and 10 boxes yellow. How many boxes are in the warehouse?'
    add('known-warehouse-original', 'known', [], original, warehouse, 20, owners=('warehouse',))
    add('known-warehouse-article', 'known', [],
        'in the warehouse are 10 red boxes and 10 yellow boxes. how many boxes are in the warehouse?',
        warehouse, 20, owners=('warehouse',))
    add('known-warehouse-typing', 'known', [],
        'in the warehouse are 10 red boxes and 10 yellow bixes. how many boxes are in the warehouse?',
        warehouse, 20, owners=('warehouse',))
    query = 'how many bixes are in the warehouse?'
    add('known-warehouse-typing-in-context', 'known', [original], query, warehouse[-1:], 20,
        edits=[dict(span=list(re.search('bixes', query).span()), replacement='boxes')], owners=('warehouse',))
    return public, private


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    public, private = build()
    for name, rows in (('public.json', public), ('custodian.json', private)):
        with (args.out / name).open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(rows, stream, indent=2, ensure_ascii=True)
            stream.write('\n')


if __name__ == '__main__':
    main()
