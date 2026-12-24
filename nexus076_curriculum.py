"""Versioned E1 curriculum. All labels and templates stay outside runtime inference."""
from dataclasses import dataclass
import random

from nexus076_e1 import sem


@dataclass(frozen=True)
class Example:
    text: str
    binding: tuple[str, str, int] | None
    group: int
    family: str


TRAIN = {
    'owns': '{name} owns {quantity} {item}.',
    'has': '{name} has {quantity} {item}.',
    'belong': '{quantity} {item} belong to {name}.',
    'owner': '{name} is the owner of {quantity} {item}.',
    'possession': 'In {name} possession are {quantity} {item}.',
    'retains': '{name} keeps {quantity} {item}.',
}
DEV = {
    'inverted': 'The keeper of {quantity} {item} is {name}.',
    'held': '{quantity} {item} are held by {name}.',
    'listed': '{name} is listed as owning {quantity} {item}.',
}
EXAM = {
    'attributed': '{quantity} {item} are the property of {name}.',
    'count': 'The number of {item} owned by {name} is {quantity}.',
    'possesses': 'Among the things {name} possesses are {quantity} {item}.',
    'legal': 'Ownership of {quantity} {item} rests with {name}.',
}
LEXICON = {
    'train': ('Mira Rohan Inez Ada Finn Tessa Amari Leona Bruno Cyril Zara Kai',
              'coins shells pens crates lanterns cups keys beads'),
    'dev': ('Nora Pavel Nia Elias Gwen Tariq', 'gems plates ropes mugs'),
    'exam': ('Alice Jem Omar Dina Rowan Vera Niko Priya', 'books maps stamps bolts'),
}
SMALL = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'zero ten twenty thirty forty fifty sixty'.split()


def number(n, style):
    if style == 0:
        return str(n)
    if n == 12 and style == 2:
        return 'a dozen'
    if n < 20:
        return SMALL[n]
    tens, units = divmod(n, 10)
    return TENS[tens] + (' ' + SMALL[units] if units else '')


def split(which, groups, seed):
    rng = random.Random(seed)
    names, items = (value.split() for value in LEXICON[which])
    families = {'train': TRAIN, 'dev': DEV, 'exam': EXAM}[which]
    seen = set()
    rows = []
    for group in range(groups):
        name, item = rng.choice(names), rng.choice(items)
        n = rng.choice([12, rng.randrange(65), rng.randrange(65)])
        for k, (family, template) in enumerate(families.items()):
            surface = (name, name.lower(), name.upper())[(group+k)%3]
            text = template.format(name=surface, item=item, quantity=number(n, (k+group)%3))
            if text.casefold() not in seen:
                rows.append(Example(text, (name.casefold(), item, n), group, family))
                seen.add(text.casefold())
        if group % 2 == 0:
            negative = {
                'train': f'{name} needs {number(n, group%3)} {item}.',
                'dev': f'{name} wants to buy {number(n, group%3)} {item}.',
                'exam': f'{name} hopes to acquire {number(n, group%3)} {item}.',
            }[which]
            if negative.casefold() not in seen:
                rows.append(Example(negative, None, group, 'non_ownership'))
                seen.add(negative.casefold())
    return rows


def labels(example):
    if example.binding is None:
        return (-100, -100, -100, 0)
    entity, item, amount = example.binding
    words = [token.casefold() for token in sem.words(example.text)]
    return (words.index(entity), words.index(item), amount, 1)

