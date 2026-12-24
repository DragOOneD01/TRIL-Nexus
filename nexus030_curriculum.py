"""NEXUS-030 Causal Consequence Curriculum (disjoint train/dev) + NEXUS-029 replay.

Teaches:
1. Explicit causal rules (YES and NO) + paired counterfactual rule flips.
2. Multi-hop 2-step causal chains (A -> B -> C).
3. Background action consequences (destroy -> not survive, unplug -> not run, drain -> not full,
   lock -> not open) including counterfactual overrides.
4. Genuine causal uncertainty (comparing units/items without combat/outcome rules -> UNCERTAIN).
5. Bidirectional reverse realization for YES / NO / UNCERTAIN.
"""

import random

import nexus028 as old
import nexus028r14_model as r14_model
import nexus029_curriculum as r29_cur
import nexus030_contract as contract


SEED = 30030

TRAIN_OBJECTS = (
    'satellites', 'robots', 'engines', 'pumps', 'valves', 'panels', 'cables',
    'motors', 'vessels', 'towers', 'sensors', 'batteries', 'gates', 'tanks',
)
DEV_OBJECTS = ('turbines', 'beacons', 'relays', 'antennas', 'capsules', 'scanners')

TRAIN_CAUSE_PAIRS = (
    ('overheated', 'shutdown'),
    ('flooded', 'stall'),
    ('corroded', 'leak'),
    ('cracked', 'break'),
    ('jammed', 'halt'),
    ('pressurized', 'burst'),
    ('shielded', 'endure'),
    ('calibrated', 'stabilize'),
)
DEV_CAUSE_PAIRS = (
    ('degraded', 'fail'),
    ('reinforced', 'hold'),
    ('insulated', 'persist'),
    ('clogged', 'overflow'),
)

TRAIN_MID_STATES = ('damaged', 'weakened', 'stressed', 'unstable')
DEV_MID_STATES = ('compromised', 'strained')

TRAIN_WORLD_ACTIONS = (
    ('destroy', 'survive', 'NO'),
    ('unplug', 'run', 'NO'),
    ('drain', 'full', 'NO'),
    ('lock', 'open', 'NO'),
    ('burn', 'intact', 'NO'),
    ('repair', 'work', 'YES'),
)
DEV_WORLD_ACTIONS = (
    ('demolish', 'survive', 'NO'),
    ('disconnect', 'run', 'NO'),
    ('seal', 'open', 'NO'),
    ('shatter', 'intact', 'NO'),
)

TRAIN_TRAITS = ('agile', 'fast', 'heavy', 'armored', 'light', 'sturdy', 'nimble', 'tall')
DEV_TRAITS = ('swift', 'bulky', 'plated', 'compact')


def build_causal_rows(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (101 if dev else 100))
    objs = DEV_OBJECTS if dev else TRAIN_OBJECTS
    cpairs = DEV_CAUSE_PAIRS if dev else TRAIN_CAUSE_PAIRS
    mids = DEV_MID_STATES if dev else TRAIN_MID_STATES
    wacts = DEV_WORLD_ACTIONS if dev else TRAIN_WORLD_ACTIONS
    traits = DEV_TRAITS if dev else TRAIN_TRAITS
    rows = []

    def add_causal(text, facts, rules, ent, out, verdict, group):
        rows.append(old.row('@forward', text, contract.causal_target(facts, rules, ent, out), group))
        nat = {'kind': 'causal', 'status': 'ANSWER', 'verdict': verdict, 'entity': ent, 'outcome': out}
        rows.append(old.row('@reverse', contract.reverse_source(nat),
                            contract.reverse_causal_target(nat), 'r30_rev_causal', {'native': nat}))

    # 1. Explicit causal rule + paired counterfactual flip (YES vs NO)
    for i in range(24 if dev else 160):
        obj = rng.choice(objs)
        cause, effect = rng.choice(cpairs)
        if dev:
            t_pos = f'Whenever {obj} are {cause}, they {effect}. The {obj} are {cause}. Will the {obj} {effect}?'
            t_neg = f'Whenever {obj} are {cause}, they do not {effect}. The {obj} are {cause}. Will the {obj} {effect}?'
        else:
            t_pos = (
                f'If {obj} are {cause}, they {effect}. The {obj} are {cause}. Will {obj} {effect}?',
                f'Being {cause} causes {obj} to {effect}. These {obj} are {cause}. Will they {effect}?',
            )[i % 2]
            t_neg = (
                f'If {obj} are {cause}, they do not {effect}. The {obj} are {cause}. Will {obj} {effect}?',
                f'Being {cause} prevents {obj} from {effect}. These {obj} are {cause}. Will they {effect}?',
            )[i % 2]
        add_causal(t_pos, [(obj, cause)], [(cause, effect, False)], obj, effect, 'YES', 'r30_causal_rule')
        add_causal(t_neg, [(obj, cause)], [(cause, effect, True)], obj, effect, 'NO', 'r30_causal_rule')

    # 2. 2-hop causal chain (entity -> cause -> mid -> effect)
    for i in range(20 if dev else 120):
        obj = rng.choice(objs)
        cause, effect = rng.choice(cpairs)
        mid = rng.choice(mids)
        if dev:
            text = f'Being {cause} makes {obj} {mid}, and being {mid} causes them to {effect}. The {obj} are {cause}. Will {obj} {effect}?'
        else:
            text = f'If {obj} are {cause}, they become {mid}. Anything {mid} will {effect}. The {obj} are {cause}. Will {obj} {effect}?'
        add_causal(text, [(obj, cause)], [(cause, mid, False), (mid, effect, False)], obj, effect, 'YES', 'r30_causal_chain')

    # 3. Implicit world-action causal consequence (e.g. destroy -> not survive) + counterfactual override!
    for i in range(24 if dev else 160):
        obj = rng.choice(objs)
        act, out, verdict = rng.choice(wacts)
        if dev:
            text = f'I have 2 {obj}. Before long I will {act} them. Do you think the {obj} will {out} in the end?'
        else:
            text = (
                f'I have 2 {obj}. I plan to {act} them. Will the {obj} {out} in the end?',
                f'We will {act} the {obj} today. Do you think the {obj} will {out}?',
                f'Before I {act} the {obj}, do you think the {obj} will {out} in the end?',
            )[i % 3]
        add_causal(text, [(obj, act)], [], obj, out, verdict, 'r30_causal_world')

        # Counterfactual override of background knowledge (e.g., in this simulation, destroyed items still survive!)
        if i % 2 == 0 and verdict == 'NO':
            cf_text = (
                f'In this simulation, items that you {act} still {out}. I {act} the {obj}. Will the {obj} {out}?'
                if not dev else
                f'Under this test rule, anything you {act} will still {out}. I {act} the {obj}. Will the {obj} {out}?'
            )
            add_causal(cf_text, [(obj, act)], [(act, out, False)], obj, out, 'YES', 'r30_causal_override')

    # 4. Genuine uncertainty (traits without causal outcome rules -> UNCERTAIN)
    for i in range(20 if dev else 120):
        t1, t2 = rng.sample(traits, 2)
        u1 = f'Unit{rng.randint(1, 9)}'
        u2 = f'Unit{rng.randint(10, 19)}'
        if dev:
            text = f'{u1} is {t1} while {u2} is {t2}. Will {u1} win?'
        else:
            text = (
                f'{u1} is {t1} and {u2} is {t2}. Which one will win? Will {u1} win?',
                f'I have two units: {u1} is {t1} and {u2} is {t2}. Will {u1} win?',
            )[i % 2]
        add_causal(text, [(u1, t1), (u2, t2)], [], u1, 'win', 'UNCERTAIN', 'r30_causal_uncertain')

    return rows


def build_datasets_030(x, a, parent_dir):
    """Combine all NEXUS-029 datasets with NEXUS-030 @causal lessons."""
    _, base_train, base_dev = r29_cur.build_datasets_029(x, a, parent_dir)
    splits = {'train': list(base_train), 'dev': list(base_dev)}

    for split in ('train', 'dev'):
        extra = build_causal_rows(split)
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
        ['@causal', '@rule', '@rule_neg', '@ask_causal', '@verdict:YES', '@verdict:NO', '@verdict:UNCERTAIN',
         '@attr', '@ask_entity', '@sg', '@pl', '@quantity', '@lit', '@missing', '@out', '@reject', '@end']
        + [contract.r29_contract.unit_token(u) for u in contract.r29_contract.UNITS]
        + ['@calc:' + op for op in contract.r29_contract.OPERATIONS]
        + ['@basis:stated_rates', '@basis:provided_quantities']
    )
    missing = [m for m in extra_markers if m not in vocab.stoi]
    if missing:
        vocab.itos = vocab.itos + missing
        vocab.stoi = {tok: i for i, tok in enumerate(vocab.itos)}
        vocab.n = len(vocab.itos)
    return vocab, train, dev
