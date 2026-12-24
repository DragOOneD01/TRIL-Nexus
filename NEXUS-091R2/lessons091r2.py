"""Native inventory lesson targets. Surface seeds are offline teacher inputs only."""

import random


FAMILIES = ('declaration', 'transition', 'objective', 'composition')
QUESTIONS = ('current', 'initial')
FIELDS = dict(init=('owner', 'item', 'attribute', 'quantity'),
              add=('owner', 'item', 'attribute', 'quantity'),
              sub=('owner', 'item', 'attribute', 'quantity'),
              move=('owner', 'recipient', 'item', 'attribute', 'quantity'),
              current=('owner', 'item', 'attribute'), initial=('owner', 'item', 'attribute'))
NOUNS = {
    'train': ('books', 'pears', 'cups', 'tools', 'boxes', 'apples'),
    'dev': ('lamps', 'buttons', 'bags', 'cables', 'pots', 'bottles'),
    'exam': ('ribbons', 'stools', 'jars', 'brushes', 'pencils', 'spools'),
}
PREFIX = {'train': ('Ler', 'Tiv', 'Mav'), 'dev': ('Pol', 'Kev', 'Dan'), 'exam': ('Fen', 'Sor', 'Rel')}
SUFFIX = ('ina', 'ani', 'aro', 'ian', 'iel', 'esa', 'ava', 'or', 'ima', 'ure', 'ira', 'ev')


def op(name, owner, item, attr, quantity=None):
    row = dict(op=name, owner=owner.casefold(), item=item, attribute=attr)
    if quantity is not None:
        row['quantity'] = quantity
    return row


def lesson(partition, index):
    rng = random.Random({'train': 19331, 'dev': 19255, 'exam': 19573}[partition] + index)
    owner = rng.choice(PREFIX[partition]) + rng.choice(SUFFIX)
    item, other = rng.sample(NOUNS[partition], 2)
    attr, alt = rng.sample(('red', 'green', 'yellow', 'blue'), 2)
    initial = rng.randrange(8, 70)
    n = rng.randrange(1, 8)
    family = FAMILIES[index % len(FAMILIES)]
    action = ('add', 'sub')[(index // 4) % 2]
    question = QUESTIONS[(index // 8) % 2]
    inventory = op('init', owner, item, attr, initial)
    update = op(action, owner, item, attr, n)
    goal = op(question, owner, item, attr)
    background = []
    phrase = f'{attr} {item}'
    first = f'{owner} owns {initial} {phrase}.'
    event = f'{owner} {"receives" if action == "add" else "loses"} {n} {phrase}.'
    ask = (f'How many {phrase} does {owner} have left?' if question == 'current'
           else f'How many {phrase} did {owner} have initially?')
    if partition != 'train':
        first = f'{owner} has {initial} {phrase}.'
        event = f'{owner} {"gets" if action == "add" else "uses"} {n} {phrase}.'
    if family == 'declaration':
        operations, text = [inventory], first
    elif family == 'transition':
        operations, text, background = [update], event, [inventory]
    elif family == 'objective':
        operations, text, background = [goal], ask, [inventory, update]
    elif partition == 'train':
        operations, text = [inventory, update, goal], ' '.join((first, event, ask))
    else:
        alternate = op('init', owner, other, alt, initial + 2)
        side = f'{owner} owns {initial + 2} {alt} {other}.'
        operations, text = [inventory, alternate, goal], ' '.join((first, side, ask))
    return dict(id=f'{partition}-{index:04}', family=family, background=background,
                operations=operations, seed=text)


def output_frame(owner, item, attribute, quantity):
    return dict(op='value', owner=owner, item=item, attribute=attribute, quantity=quantity)
