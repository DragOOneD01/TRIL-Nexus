# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Drimbe Dragos Nicolae Petrisor
"""Public Semantic Contract v2 demonstration.

This is an evaluation/documentation smoke demo using only the Python standard
library. It mirrors the authored schema-oracle idea documented in
NEXUS-116R2/audit116r2.py for a small set of examples. It is NOT neural model
inference, NOT a runtime answer generator and NOT evidence of model capability.
Its purpose is to give an external reader a reproducible execution path that
does not depend on private checkpoints, sealed exams or local run folders.

Run from the public repository root:
    .\.venv-neural\Scripts\python.exe .\examples\public_contract_demo.py
"""

# Minimal factorized templates from the Semantic Contract v2 demonstration.
# (relation, intent, structure, polarity, pattern, colored)
TEMPLATES = (
    ('@possession', '@statement', '@subject_verb_object', '@positive',
     '{owner} {verb} {qty} {item}.', False),
    ('@possession', '@ask_owner', '@which_entity', '@positive',
     'which {type} {verb} {qty} {item}?', False),
    ('@containment', '@ask_owner', '@which_entity', '@positive',
     'which {color} {type} {verb} {qty} {item}?', True),
)

# Licensed corpus verb alternants used only by this public demo oracle.
ALLOWED_VERBS = {
    ('@possession', '@statement'): ('has', 'owns', 'possesses'),
    ('@possession', '@ask_owner'): ('has', 'owns', 'possesses'),
    ('@containment', '@ask_owner'): ('contains', 'holds', 'stores'),
}


def tokenize(text):
    return text.lower().replace('.', ' . ').replace('?', ' ? ').split()


def constraint_values(row):
    return dict(row.get('constraints') or {})


def allowed_surfaces(row):
    """Return allowed surface token tuples for a small demo row."""
    values = constraint_values(row)
    allowed = set()
    for relation, intent, structure, polarity, pattern, colored in TEMPLATES:
        if (relation, intent, structure, polarity) != (
                row['relation'], row['intent'],
                row['structure'], row['polarity']):
            continue
        if structure == '@which_entity':
            has_color = values.get('@color') is not None
            if bool(colored) != has_color:
                continue
        elif colored:
            continue
        owner = row.get('owner', '@none')
        item = row.get('item', '')
        quantity = row.get('quantity', '')
        owner = '' if owner == '@none' else owner
        item = '' if item == '@none' else item
        quantity = '' if quantity == '@none' else quantity
        type_token = values.get('@type') or ''
        color_token = values.get('@color') or ''
        for verb in ALLOWED_VERBS.get((relation, intent), ()):
            text = pattern.format(
                owner=owner, item=item, qty=quantity, verb=verb,
                type=type_token, color=color_token).lower()
            allowed.add(tuple(tokenize(text)))
    return allowed


def schema_faithful(row, candidate):
    return tuple(tokenize(candidate)) in allowed_surfaces(row)


def row(text, intent, relation, structure, polarity,
        owner='@none', item='', quantity='', constraints=None):
    return dict(
        text=text, intent=intent, relation=relation, structure=structure,
        polarity=polarity, owner=owner, item=item, quantity=quantity,
        constraints=dict(constraints or {}))


def main():
    base = row('alice has 3 apples.', '@statement', '@possession',
               '@subject_verb_object', '@positive', 'alice', 'apples', '3')
    which_person = row('which person has 3 apples?', '@ask_owner',
                       '@possession', '@which_entity', '@positive',
                       item='apples', quantity='3',
                       constraints={'@type': 'person'})
    which_box = row('which red box contains 3 apples?', '@ask_owner',
                    '@containment', '@which_entity', '@positive',
                    item='apples', quantity='3',
                    constraints={'@type': 'box', '@color': 'red'})
    cases = [
        ('licensed_synonym_accept', base,
         'alice owns 3 apples.', True),
        ('licensed_synonym_accept_2', base,
         'alice possesses 3 apples.', True),
        ('wrong_verb_reject', base,
         'alice wants 3 apples.', False),
        ('wrong_quantity_reject', base,
         'alice has 4 apples.', False),
        ('wrong_polarity_reject', base,
         'alice does not have 3 apples.', False),
        ('which_synonym_accept', which_person,
         'which person owns 3 apples?', True),
        ('which_type_change_reject', which_person,
         'which worker has 3 apples?', False),
        ('which_colored_synonym_accept', which_box,
         'which red box holds 3 apples?', True),
        ('which_color_change_reject', which_box,
         'which blue box contains 3 apples?', False),
        ('which_type_change_reject_2', which_box,
         'which red bag contains 3 apples?', False),
    ]
    failed = 0
    print('PUBLIC CONTRACT DEMO (evaluation-only; not neural inference; promotion NONE)')
    for case_id, test_row, candidate, expected in cases:
        observed = schema_faithful(test_row, candidate)
        passed = observed == expected
        failed += 0 if passed else 1
        print(f"[{'PASS' if passed else 'FAIL'}] {case_id}: "
              f"candidate={candidate!r} expected={expected} observed={observed}")
    print(f"Passed {len(cases) - failed}/{len(cases)} public contract contrasts.")
    if failed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
