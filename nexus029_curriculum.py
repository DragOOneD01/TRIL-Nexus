"""NEXUS-029 Domain-Agnostic Bilingual Curriculum.

Adds general everyday counting/arithmetic (@unit:count) across dozens of diverse domains
(inventory with distractors, add/sub chains, grouping mul/div, comparisons, missing counts,
and calibrated abstention on off-contract numeric chatter), while reusing all prior validated
kinematics, roles, counterfactuals, and @attr lessons (with @sg/@pl reverse tag).
"""

import random

import nexus028 as old
import nexus028r3_contract as base_contract
import nexus028r11_curriculum as r11_cur
import nexus028r13_contract as r13_contract
import nexus028r13_curriculum as r13_cur
import nexus028r14_model as r14_model
import nexus029_contract as contract


SEED = 29029

TRAIN_ITEMS = (
    'books', 'apples', 'chairs', 'boxes', 'tickets', 'coins', 'shirts', 'laptops',
    'tools', 'crates', 'bottles', 'seeds', 'bricks', 'pens', 'badges', 'parcels',
    'jackets', 'plates', 'folders', 'lamps', 'batteries', 'phones',
)
DEV_ITEMS = ('helmets', 'cameras', 'baskets', 'folders', 'pillows', 'spoons', 'keyboards', 'watches')

TRAIN_COLORS = ('blue', 'red', 'green', 'yellow', 'black', 'white', 'grey', 'brown')
DEV_COLORS = ('orange', 'purple', 'silver', 'gold')

TRAIN_CONTAINERS = ('crates', 'boxes', 'packs', 'shelves', 'cases', 'bins', 'bags', 'trays')
DEV_CONTAINERS = ('pallets', 'racks', 'cartons', 'buckets')

TRAIN_NAMES = ('Sam', 'Maya', 'Leo', 'Nora', 'Omar', 'Iris', 'Paul', 'Tina', 'Alex', 'Zara')
DEV_NAMES = ('Clara', 'Hugo', 'Mina', 'Theo')


def _count_step(val):
    return {'value': val, 'unit': 'count'}


def build_general_count_rows(split):
    """Domain-agnostic counting & multi-step word problems (@unit:count)."""
    dev = split == 'dev'
    rng = random.Random(SEED + (101 if dev else 100))
    items = DEV_ITEMS if dev else TRAIN_ITEMS
    colors = DEV_COLORS if dev else TRAIN_COLORS
    containers = DEV_CONTAINERS if dev else TRAIN_CONTAINERS
    names = DEV_NAMES if dev else TRAIN_NAMES
    rows = []

    def add_pair(text, plan, ans, group):
        rows.append(old.row('@forward', text, base_contract.quantity_target(plan), group))
        if ans is not None:
            native = {'kind': 'quantity', 'status': 'ANSWER', 'unit': 'count', 'answer': ans,
                      'quantity': 'total', 'basis': 'provided_quantities'}
            rows.append(old.row('@reverse', contract.reverse_source(native),
                                contract.reverse_count_target(native), 'r29_rev_count', {'native': native}))

    # 1. Inventory/stock with irrelevant color breakdown + two removals (N - A - B)
    for i in range(28 if dev else 220):
        item = rng.choice(items)
        c1, c2 = rng.sample(colors, 2)
        a = rng.randint(2, 8) if dev else rng.randint(1, 7)
        b = rng.randint(2, 8) if dev else rng.randint(1, 7)
        rem = rng.randint(3, 18) if dev else rng.randint(1, 20)
        n = a + b + rem
        x = rng.randint(1, n - 1)
        y = n - x
        if dev:
            text = f'A warehouse holds {n} {item} in inventory, {x} {c1} and {y} {c2}. It ships {a} and gives away {b}. How many {item} remain?'
        else:
            text = (
                f'I have {n} {item} in stock. {x} {c1} and {y} {c2}. I sell {a} and I donate {b}. How many {item} do I have in stock in the end?',
                f'A store has {n} {item} ({x} {c1} and {y} {c2}). They sell {a} and donate {b}. How many {item} are left?',
                f'There are {n} {item} on hand, {x} {c1} and {y} {c2}. After selling {a} and removing {b}, how many {item} remain in stock?',
            )[i % 3]
        plan = {'kind': 'quantity', 'steps': [_count_step(n), _count_step(a), {'op': 'sub'}, _count_step(b), {'op': 'sub'}], 'unit': 'count'}
        add_pair(text, plan, rem, 'r29_count_stock_sub2')

    # 2. Add & subtract counterfactual pairs (N + A - B vs N - A + B)
    for i in range(24 if dev else 180):
        item = rng.choice(items)
        n = rng.randint(20, 60) if dev else rng.randint(12, 50)
        a = rng.randint(3, 10)
        b = rng.randint(3, 10)
        if a == b:
            b += 1
        # Pair 1: add a, remove b
        if dev:
            t1 = f'The depot starts with {n} {item}. It receives {a} more and ships {b}. How many {item} does it hold now?'
            t2 = f'The depot starts with {n} {item}. It ships {a} and receives {b} more. How many {item} does it hold now?'
        else:
            t1 = (
                f'A shop has {n} {item}. It buys {a} more and sells {b}. How many {item} does it have now?',
                f'I start with {n} {item}, add {a}, and give away {b}. How many {item} are left?',
            )[i % 2]
            t2 = (
                f'A shop has {n} {item}. It sells {a} and buys {b} more. How many {item} does it have now?',
                f'I start with {n} {item}, give away {a}, and add {b}. How many {item} are left?',
            )[i % 2]
        p1 = {'kind': 'quantity', 'steps': [_count_step(n), _count_step(a), {'op': 'add'}, _count_step(b), {'op': 'sub'}], 'unit': 'count'}
        p2 = {'kind': 'quantity', 'steps': [_count_step(n), _count_step(a), {'op': 'sub'}, _count_step(b), {'op': 'add'}], 'unit': 'count'}
        add_pair(t1, p1, n + a - b, 'r29_count_add_sub')
        add_pair(t2, p2, n - a + b, 'r29_count_add_sub')

    # 3. Grouping multiplication + add / sub (M * K + R and M * K - S)
    for i in range(24 if dev else 180):
        item = rng.choice(items)
        cont = rng.choice(containers)
        m = rng.randint(4, 9) if dev else rng.randint(2, 8)
        k = rng.randint(6, 15) if dev else rng.randint(3, 12)
        extra = rng.randint(2, 12)
        if i % 2 == 0:
            if dev:
                text = f'A supplier loads {m} {cont} with {k} {item} each plus {extra} loose {item}. What is the total number of {item}?'
            else:
                text = (
                    f'There are {m} {cont} with {k} {item} each and {extra} extra {item}. How many {item} in total?',
                    f'A clerk packs {m} {cont} of {k} {item} each and keeps {extra} spare {item}. How many {item} altogether?',
                )[(i // 2) % 2]
            plan = {'kind': 'quantity', 'steps': [_count_step(m), _count_step(k), {'op': 'mul'}, _count_step(extra), {'op': 'add'}], 'unit': 'count'}
            add_pair(text, plan, m * k + extra, 'r29_count_mul_comb')
        else:
            sold = min(extra, m * k - 1)
            if dev:
                text = f'A supplier opens {m} {cont} containing {k} {item} each and removes {sold} {item}. How many {item} remain?'
            else:
                text = (
                    f'A store opens {m} {cont} of {k} {item} each and sells {sold} {item}. How many {item} are left?',
                    f'There are {m} {cont} with {k} {item} each. After donating {sold} {item}, how many {item} remain?',
                )[(i // 2) % 2]
            plan = {'kind': 'quantity', 'steps': [_count_step(m), _count_step(k), {'op': 'mul'}, _count_step(sold), {'op': 'sub'}], 'unit': 'count'}
            add_pair(text, plan, m * k - sold, 'r29_count_mul_comb')

    # 4. Equal sharing division (N / G)
    for i in range(20 if dev else 140):
        item = rng.choice(items)
        cont = rng.choice(containers)
        g = rng.randint(4, 12) if dev else rng.randint(2, 9)
        q = rng.randint(5, 16) if dev else rng.randint(2, 14)
        n = g * q
        if dev:
            text = f'Distribute {n} {item} evenly across {g} {cont}. How many {item} go into each?'
        else:
            text = (
                f'{n} {item} are divided equally among {g} {cont}. How many {item} per group?',
                f'If {n} {item} are shared equally between {g} people, how many {item} does each person get?',
            )[i % 2]
        plan = {'kind': 'quantity', 'steps': [_count_step(n), _count_step(g), {'op': 'div'}], 'unit': 'count'}
        add_pair(text, plan, q, 'r29_count_div')

    # 5. Simple comparison difference (A - B)
    for i in range(20 if dev else 140):
        item = rng.choice(items)
        u, v = rng.sample(names, 2)
        b = rng.randint(10, 40) if dev else rng.randint(4, 30)
        diff = rng.randint(5, 25)
        a = b + diff
        if dev:
            text = f'{u} owns {a} {item} whereas {v} owns {b} {item}. How many more {item} does {u} own?'
        else:
            text = f'{u} has {a} {item} and {v} has {b} {item}. How many more {item} does {u} have?'
        plan = {'kind': 'quantity', 'steps': [_count_step(a), _count_step(b), {'op': 'sub'}], 'unit': 'count'}
        add_pair(text, plan, diff, 'r29_count_diff')

    # 6. Missing count operand (N - missing count)
    for i in range(18 if dev else 120):
        item = rng.choice(items)
        n = rng.randint(25, 80) if dev else rng.randint(15, 60)
        if dev:
            text = f'A storeroom starts with {n} {item} and dispatches an unspecified number. How many {item} remain? The dispatched count is omitted.'
        else:
            text = (
                f'A depot holds {n} {item} and ships some out, but the number shipped is not given yet. How many {item} remain?',
                f'I have {n} {item} and sell some, though I have not supplied how many were sold. How many {item} are left?',
            )[i % 2]
        plan = {'kind': 'quantity', 'steps': [_count_step(n), _count_step(None), {'op': 'sub'}], 'unit': 'count'}
        add_pair(text, plan, None, 'r29_count_missing')

    # 7. Calibrated abstention on off-contract / nonsense numeric chatter -> @reject @end
    if dev:
        chatter = (
            'Building 12 has 4 elevators and gate 9 is blue. Who won the game?',
            'Ticket 88 was printed on desk 3. What is the weather tomorrow?',
            'Chapter 5 mentions 2 rivers and 6 bridges. Can you tell a joke?',
        )
    else:
        chatter = (
            'My phone number is 555 and my house number is 42. What is the weather?',
            'Platform 9 has 2 benches and code 17 is printed there. Tell me a story.',
            'Locker 14 holds 3 keys and page 8 was torn. What time is dinner?',
            'Seat 22 is near row 5 and gate 3 is open. How are you doing today?',
            'Version 4 was released on day 12 with 2 patches. Good afternoon.',
        )
    for txt in chatter:
        rows.append(old.row('@forward', txt, ['@reject', '@end'], 'r29_reject_chatter'))

    return rows


def build_datasets_029(x, a, parent_dir):
    """Build complete disjoint train/dev datasets for NEXUS-029."""
    _, base_train, base_dev = r11_cur.build_datasets(x, a, parent_dir)
    splits = {'train': list(base_train), 'dev': list(base_dev)}

    for split in ('train', 'dev'):
        # Include R13 @attr (with updated @sg/@pl reverse source!) + R13 subtraction + R29 general count
        attr_rows = []
        for r in r13_cur.build_attr_rows(split):
            if r['mode'] == '@reverse' and r.get('meta', {}).get('native'):
                nat = r['meta']['native']
                r = old.row('@reverse', contract.reverse_source(nat),
                            r13_contract.reverse_attr_target(nat), 'r29_rev_attr', {'native': nat})
            attr_rows.append(r)

        extra = attr_rows + r13_cur.build_subtraction_rows(split) + build_general_count_rows(split)
        unique = {tuple(r['source']): r for r in splits[split]}
        for row in extra:
            if len(row['source']) > r14_model.LIMIT or len(row['target']) + 1 > r14_model.MAX_DECODE_TOKENS:
                continue
            target = [tok.casefold() if isinstance(tok, str) and row['mode'] == '@reverse' else tok
                      for tok in row['target']]
            row = dict(row, target=target)
            unique.setdefault(tuple(row['source']), row)
        splits[split] = list(unique.values())

    train = splits['train']
    train_sources = {tuple(r['source']) for r in train}
    dev = [r for r in splits['dev'] if tuple(r['source']) not in train_sources]

    journal = x.mod.Journal.restore(parent_dir / 'language_memory_final.jsonl')
    pairs = old.lexical(old.b.Lexicon(x.mod, journal), x)
    ops = sorted({proc for _, proc in pairs})
    vocab = old.Vocab(train, ops)
    extra_markers = (
        ['@attr', '@ask_entity', '@sg', '@pl', '@quantity', '@lit', '@missing', '@out', '@reject', '@end']
        + [contract.unit_token(u) for u in contract.UNITS]
        + ['@calc:' + op for op in contract.OPERATIONS]
        + ['@basis:stated_rates', '@basis:provided_quantities']
    )
    missing = [m for m in extra_markers if m not in vocab.stoi]
    if missing:
        vocab.itos = vocab.itos + missing
        vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
        vocab.n = len(vocab.itos)
    return vocab, train, dev
