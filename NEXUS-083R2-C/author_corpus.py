"""Offline authoring only. The encoder receives the public text file."""

from collections import Counter
from hashlib import sha256
import random
from string import Formatter

from nexus071r3_grounder import tokenize_words

SEED = 83051
AXES = ('source', 'destination', 'direction', 'two_hop')
SETS = {
    'study': (128, 'Arven Boral Celdin Dovek Erdel Foren Galvek Herol Irden Jarvel Kavor Lorven Merdal Neral'),
    'dev': (32, 'Anira Belora Carisa Delira Esali Felora Gavira Helisa Ilara Javira Kelora Levira Melisa Nelara'),
    'exam': (64, 'Aldrek Brast Cindrel Dornak Eslor Franik Grast Halvek Istrel Jandek Krolen Laskor Mordek Naskel'),
}
# The second form places the destination first and lists the facts in reverse order.
FORMS = {
    'study': (('{src} {pred} to {dst}.', 'leads', 'The spare stop is {spare}.'),
              ('{dst} {pred} a link from {src}.', 'receives', '{spare} is the spare stop.')),
    'dev': (('{src} {pred} a connection to {dst}.', 'sends', 'The reserve station is {spare}.'),
            ('{dst} is {pred} directly from {src}.', 'reached', '{spare} serves as the reserve station.')),
    'exam': (('{src} has an outgoing {pred} to {dst}.', 'route', 'The unused waypoint is {spare}.'),
             ('{dst} is the destination of a route {pred} at {src}.', 'starting',
              '{spare} is listed as the unused waypoint.')),
}


def marked(template, values, names):
    text = ''
    tokens = []
    positions = {}
    for literal, field, _, _ in Formatter().parse(template):
        text += literal
        tokens.extend(tokenize_words(literal))
        if field is not None:
            word = values[field]
            assert tokenize_words(word) == [word]
            positions[names[field]] = len(tokens)
            tokens.append(word)
            text += word
    assert tokenize_words(text) == tokens
    return text, positions


def realize(preset, edges, spare, form):
    template, predicate, spare_template = preset
    facts = [
        marked(template, {'src': src, 'dst': dst, 'pred': predicate},
               {'src': f'source{i}', 'dst': f'destination{i}', 'pred': f'predicate{i}'})
        for i, (src, dst) in enumerate(edges, 1)
    ]
    spare_fact = marked(spare_template, {'spare': spare}, {'spare': 'spare'})
    if form == 0:
        clauses = [*facts, spare_fact]
    else:
        clauses = [spare_fact, *reversed(facts)]
    spans = {}
    offset = 0
    for text, roles in clauses:
        spans.update({role: i + offset for role, i in roles.items()})
        offset += len(tokenize_words(text))
    return ' '.join(text for text, _ in clauses), spans


def contrasts(axis, a, b, c, d):
    if axis == 'source':
        return (([(a, b)], c), ([(c, b)], a))
    if axis == 'destination':
        return (([(a, b)], c), ([(a, c)], b))
    if axis == 'direction':
        return (([(a, b)], c), ([(b, a)], c))
    return (([(a, b), (b, c)], d), ([(a, b), (d, c)], b))


def build():
    rng = random.Random(SEED)
    inputs, references = {}, {}
    for split, (size, vocabulary) in SETS.items():
        names = vocabulary.split()
        seen_triples, seen_quartets = set(), set()
        inputs[split], references[split] = [], []
        for index in range(size):
            axis = AXES[index % len(AXES)]
            picks = rng.sample(names, 4)
            while tuple(sorted(picks[:3])) in seen_triples or tuple(sorted(picks)) in seen_quartets:
                picks = rng.sample(names, 4)
            seen_triples.add(tuple(sorted(picks[:3])))
            seen_quartets.add(tuple(sorted(picks)))
            meanings = contrasts(axis, *picks)
            # Which side carries the anchor graph is randomized independently of each form.
            if rng.randrange(2):
                meanings = meanings[::-1]
            group = f'{split}-{index:03d}'
            bags = {}
            for meaning, (edges, spare) in enumerate(meanings):
                for form, preset in enumerate(FORMS[split]):
                    text, positions = realize(preset, edges, spare, form)
                    tokens = tokenize_words(text)
                    assert 0 < len(tokens) <= 40
                    bag = Counter(t.casefold() for t in tokens)
                    assert form not in bags or bags[form] == bag
                    bags[form] = bag
                    case = sha256(f'{SEED}/{group}/{meaning}/{form}'.encode()).hexdigest()[:20]
                    inputs[split].append(dict(id=case, text=text))
                    references[split].append(dict(id=case, group=group, axis=axis, meaning=meaning,
                                                  form=form, edges=edges, spans=positions))
        rng.shuffle(inputs[split])
    return inputs, references
