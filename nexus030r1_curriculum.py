"""NEXUS-030R1 Causal Consequence Curriculum (alphabetic entity names compatible with old.tokens).

Fixes the Unit4 digit-splitting issue from NEXUS-030 without modifying any prior version.
"""

import random

import nexus028 as old
import nexus028r14_model as r14_model
import nexus029_curriculum as r29_cur
import nexus030_contract as contract
import nexus030_curriculum as r30_cur


SEED = 30031

TRAIN_UNIT_NAMES = ('Alpha', 'Beta', 'Gamma', 'Delta', 'Orion', 'Vega', 'Titan', 'Nova', 'Apex', 'Pulse')
DEV_UNIT_NAMES = ('Kestrel', 'Falcon', 'Condor', 'Osprey', 'Harrier', 'Merlin')


def build_causal_rows_r1(split):
    dev = split == 'dev'
    rng = random.Random(SEED + (101 if dev else 100))
    objs = r30_cur.DEV_OBJECTS if dev else r30_cur.TRAIN_OBJECTS
    cpairs = r30_cur.DEV_CAUSE_PAIRS if dev else r30_cur.TRAIN_CAUSE_PAIRS
    mids = r30_cur.DEV_MID_STATES if dev else r30_cur.TRAIN_MID_STATES
    wacts = r30_cur.DEV_WORLD_ACTIONS if dev else r30_cur.TRAIN_WORLD_ACTIONS
    traits = r30_cur.DEV_TRAITS if dev else r30_cur.TRAIN_TRAITS
    unames = DEV_UNIT_NAMES if dev else TRAIN_UNIT_NAMES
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

    # 3. Implicit world-action causal consequence + counterfactual override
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

        if i % 2 == 0 and verdict == 'NO':
            cf_text = (
                f'In this simulation, items that you {act} still {out}. I {act} the {obj}. Will the {obj} {out}?'
                if not dev else
                f'Under this test rule, anything you {act} will still {out}. I {act} the {obj}. Will the {obj} {out}?'
            )
            add_causal(cf_text, [(obj, act)], [(act, out, False)], obj, out, 'YES', 'r30_causal_override')

    # 4. Genuine uncertainty (alphabetic unit names -> single tokens in old.tokens!)
    for i in range(20 if dev else 120):
        t1, t2 = rng.sample(traits, 2)
        u1, u2 = rng.sample(unames, 2)
        if dev:
            text = f'{u1} is {t1} while {u2} is {t2}. Will {u1} win?'
        else:
            text = (
                f'{u1} is {t1} and {u2} is {t2}. Which one will win? Will {u1} win?',
                f'I have two units: {u1} is {t1} and {u2} is {t2}. Will {u1} win?',
            )[i % 2]
        add_causal(text, [(u1, t1), (u2, t2)], [], u1, 'win', 'UNCERTAIN', 'r30_causal_uncertain')

    return rows


def build_datasets_030r1(x, a, parent_dir):
    _, base_train, base_dev = r29_cur.build_datasets_029(x, a, parent_dir)
    splits = {'train': list(base_train), 'dev': list(base_dev)}

    for split in ('train', 'dev'):
        extra = build_causal_rows_r1(split)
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
