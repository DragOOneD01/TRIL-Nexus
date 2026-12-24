"""Synthetic training data and reproducible split authoring. Never imported by the translator."""
import random

# Each variant is glossed only here. Format fields correspond to record arguments.
FORMS = {
    '@stock+': ('{0} has {2} {1}', '{0} owns {2} {1}', '{2} {1} belong to {0}',
                '{0} keeps {2} {1}', '{0} is the owner of {2} {1}', '{2} {1} are in {0} inventory'),
    '@stock-': ('{0} does not have {2} {1}', '{0} does not own {2} {1}',
                '{2} {1} do not belong to {0}', '{0} does not keep {2} {1}',
                '{0} is not the owner of {2} {1}', '{2} {1} are absent from {0} inventory'),
    '@edge+': ('{0} is {1} {2}', '{2} has {0} {1} it', '{0} stands {1} {2}',
               '{0} lies {1} {2}', 'Relative to {2} , {0} is {1} it', '{0} sits {1} {2}'),
    '@edge-': ('{0} is not {1} {2}', '{2} does not have {0} {1} it', '{0} does not stand {1} {2}',
               '{0} does not lie {1} {2}', 'Relative to {2} , {0} is not {1} it', '{0} is not situated {1} {2}'),
    '@identity+': ('{0} has the role of {1}', '{0} belongs to class {1}', '{0} is classified as {1}',
                   '{0} qualifies as a {1}', '{0} can be classified as {1}', '{1} is the class of {0}'),
    '@identity-': ('{0} does not have the role of {1}', '{0} does not belong to class {1}', '{0} is not classified as {1}',
                   '{0} does not qualify as a {1}', '{0} cannot be classified as {1}', '{1} is not the class of {0}'),
    '@count': ('how many {1} does {0} have', 'how many {1} belong to {0}', 'what is the count of {1} held by {0}',
               'how many {1} does {0} own', 'what number of {1} does {0} possess', 'give the count of {1} for {0}'),
    '@value': ('{0} has {2} {1}', '{0} owns {2} {1}', '{2} {1} belong to {0}',
               '{0} keeps {2} {1}', '{0} is the owner of {2} {1}', '{2} {1} are in {0} inventory'),
    '@unknown': ('the answer is uncertain', 'there is insufficient evidence', 'the information is incomplete',
                 'the result is unknown', 'there is no definite answer', 'the premises do not settle the question'),
}
LEXICON = {
    'train': ('Alice Bram Carla Deon Elin Fred Greta Hugo Ivo Jade Kira Luis Mona Nils Oren Paul Quinn Rhea Sara Tom',
              'books coins maps cups seeds tools lamps plates pears kites', 1, 61),
    'dev': ('Uma Vera Walt Xena Yara Zed', 'folders tokens pens bolts bags shells', 61, 93),
    'exam': ('Ada Brynn Cato Della Ewan Farah Gita Hemi Ines Juno',
             'marbles bells reeds pins bricks arrows boats flags', 93, 126),
}
RELATIONS = ('before', 'above', 'behind')
CLASSES = ('pilot', 'artist', 'teacher', 'baker')


def render(frames, variant):
    pieces = []
    for frame in frames:
        tag = frame[0]
        if tag + '+' in FORMS:
            form = FORMS[tag + ('+' if frame[-1] else '-')]
            values = frame[1:-1]
        else:
            form = FORMS[tag]
            values = frame[1:]
        terminal = ' ?' if tag == '@count' else ' .'
        pieces.append(form[variant % len(form)].format(*values) + terminal)
    return ' '.join(pieces)


def examples(split, size):
    names, items, low, high = LEXICON[split]
    names, items = names.split(), items.split()
    rng = random.Random({'train': 81001, 'dev': 81002, 'exam': 81003}[split])
    rows = []
    for i in range(size):
        a, b = rng.sample(names, 2)
        item, other_item = rng.sample(items, 2)
        q, other_q = rng.sample(range(low, high), 2)
        relation = rng.choice(RELATIONS)
        classification = rng.choice(CLASSES)
        family = i % 12
        pos = ('@stock', a, item, q, True)
        edge = ('@edge', a, relation, b, True)
        identity = ('@identity', a, classification, True)
        public = []
        if family in (0, 1, 2):
            graph = [pos]
            negative = [('@stock', b, item, q, True) if family == 0 else
                        ('@stock', a, item, other_q, True) if family == 1 else
                        ('@stock', a, other_item, q, True)]
        elif family == 3:
            graph, negative = [(*pos[:-1], False)], [pos]
        elif family in (4, 5):
            graph = [edge if family == 4 else (*edge[:-1], False)]
            negative = [('@edge', b, relation, a, graph[0][-1])]
        elif family in (6, 7):
            graph, negative = [identity if family == 6 else (*identity[:-1], False)], [('@identity', b, classification, True)]
        elif family in (8, 9):
            graph = [pos, edge] if family == 8 else [edge, identity, pos]
            negative = [*graph[:-1], (*graph[-1][:-1], False)]
        elif family == 10:
            graph, negative = [('@count', a, item)], [('@count', b, item)]
            public = [pos]
        else:
            graph, negative = [('@unknown',)], [identity]
        names_by_family = ('entity', 'quantity', 'item', 'negation', 'direction', 'negative-edge',
                           'identity', 'negative-identity', 'multiple', 'multiple-3',
                           'query-with-observation', 'explicit-uncertainty')
        # Exam construction IDs 4/5 never occur in training. Separate known-construction
        # slices let the report distinguish lexical from both kinds of distribution shift.
        variant = i % 3 if split == 'train' else (3 if split == 'dev' else (i // 12) % 2 + 4)
        second = (variant + 1) % 3 if split == 'train' else (3 if split == 'dev' else 9 - variant)
        row = dict(id=f'{split}-{i:04d}', family=names_by_family[family],
                   graph=graph, text=render(graph, variant), paraphrase=render(graph, second),
                   negative=negative, distractor=render(negative, variant), form=variant,
                   public=public, result=[('@value', a, item, q)] if public else [])
        if split != 'exam' and family in (0, 1, 2, 10):
            row['result'] = [('@value', a, item, q)]
        rows.append(row)
    return rows
