"""NEXUS-118 frozen diagnostic probes for dynamic entity binding.

All cases are inference-only and use the frozen Semantic Contract v2 domain.
Gold frames are used only for scoring, never for selecting masks or producing
predictions. The suite covers:

- seen retention with the NEXUS-115 study lexicon;
- unseen development/exam entities and constraints;
- unseen entities together with OOV predicates (retain/enclose);
- unseen inflection predicates with seen entities;
- existing NEXUS-115 open-lexeme probes.

No lexical equivalence table is supplied to the model.
"""

import corpus113
import probes115


def _row(template_index, owner, item, quantity, verb,
         type_token=None, color_token=None):
    return corpus113._make_row(
        template_index, corpus113.ENTITIES113['study'],
        owner, item, quantity, type_token, color_token, verb)


def _qty_for_ask_count(quantity):
    # The template does not render quantity for @ask_count; keep a valid
    # placeholder so _make_row can build the gold row with quantity=@none.
    return quantity if quantity not in (None, '@none') else 1


def build_cases():
    cases = []
    counter = {}

    def add(category, case_id, row, note=''):
        counter[category] = counter.get(category, 0) + 1
        cases.append(dict(
            id=f'{category}-{counter[category]:02d}',
            source_id=case_id,
            category=category,
            text=row['text'],
            gold=dict(row),
            note=note,
        ))

    # 1. Seen retention: broad template coverage with study lexicon.
    seen = [
        ('pos_stmt', _row(0, 'alice', 'apples', 3, 'has')),
        ('pos_stmt_neg', _row(1, 'bob', 'books', 2, 'own')),
        ('cont_stmt', _row(8, 'box', 'pens', 5, 'contains')),
        ('cont_stmt_neg', _row(9, 'bag', 'coins', 4, 'hold')),
        ('there_with', _row(2, 'carol', 'coins', 4, '')),
        ('there_in', _row(10, 'basket', 'stones', 3, '')),
        ('ask_count_poss', _row(4, 'david', 'cups', 1, 'have')),
        ('ask_count_cont', _row(12, 'box', 'apples', 1, 'contain')),
        ('who_has_poss', _row(6, None, 'stones', 6, 'possesses')),
        ('which_cont', _row(14, None, 'apples', 3, 'contains', 'box')),
        ('which_colored_cont', _row(16, None, 'apples', 3, 'contains', 'box', 'red')),
        ('which_poss', _row(18, None, 'apples', 3, 'has', 'person')),
        ('which_poss_neg', _row(19, None, 'apples', 3, 'have', 'person')),
    ]
    for name, row in seen:
        add('seen_retention', name, row)

    # 2. Unseen development/exam entities, constraints and held-out combo.
    unseen = [
        ('unseen_name_stmt', _row(0, 'grace', 'oranges', 9, 'has')),
        ('unseen_name_stmt_neg', _row(1, 'henry', 'keys', 10, 'own')),
        ('unseen_name_qty', _row(0, 'karen', 'marbles', 13, 'has')),
        ('unseen_cont_item', _row(8, 'drawer', 'tokens', 11, 'contains')),
        ('unseen_cont_item2', _row(8, 'barrel', 'seeds', 12, 'holds')),
        ('unseen_cont_neg', _row(9, 'case', 'plates', 8, 'contain')),
        ('unseen_heldout_there_in_neg',
         _row(11, 'barrel', 'marbles', 15, '')),
        ('unseen_there_with', _row(2, 'mia', 'seeds', 14, '')),
        ('unseen_ask_count_poss', _row(4, 'liam', 'plates', 1, 'have')),
        ('unseen_ask_count_cont', _row(12, 'bin', 'keys', 1, 'contain')),
        ('unseen_who_has', _row(6, None, 'seeds', 14, 'possesses')),
        ('unseen_which_colored_cont',
         _row(16, None, 'keys', 10, 'contains', 'drawer', 'green')),
        ('unseen_which_colored_cont_neg',
         _row(17, None, 'seeds', 14, 'hold', 'chest', 'black')),
        ('unseen_which_poss',
         _row(18, None, 'oranges', 9, 'has', 'farmer')),
        ('unseen_which_poss_neg',
         _row(19, None, 'marbles', 13, 'own', 'doctor')),
    ]
    for name, row in unseen:
        add('unseen_entities', name, row)

    # 3. Unseen entities combined with OOV predicates.
    combined = [
        ('unseen_retain_poss', _row(0, 'grace', 'oranges', 9, 'retains')),
        ('unseen_retain_poss_neg', _row(1, 'henry', 'keys', 10, 'retain')),
        ('unseen_enclose_cont', _row(8, 'barrel', 'marbles', 15, 'encloses')),
        ('unseen_enclose_cont_neg', _row(9, 'drawer', 'tokens', 11, 'enclose')),
        ('unseen_retain_ask_count', _row(4, 'liam', 'plates', 1, 'retain')),
        ('unseen_retain_who', _row(6, None, 'seeds', 14, 'retains')),
        ('unseen_enclose_which_colored',
         _row(16, None, 'keys', 10, 'encloses', 'drawer', 'green')),
        ('unseen_retain_which_neg',
         _row(19, None, 'marbles', 13, 'retain', 'doctor')),
    ]
    for name, row in combined:
        add('unseen_entities_oov_predicates', name, row)

    # 4. Unseen inflection/verb forms with seen entities.
    inflection = [
        ('keeps_stmt', _row(0, 'alice', 'apples', 3, 'keeps')),
        ('stores_stmt', _row(8, 'shelf', 'apples', 6, 'stores')),
        ('houses_stmt', _row(8, 'crate', 'stones', 5, 'houses')),
        ('keep_ask_count', _row(4, 'alice', 'apples', 1, 'keep')),
        ('stores_which', _row(14, None, 'apples', 3, 'stores', 'box')),
        ('keeps_which', _row(18, None, 'pens', 2, 'keeps', 'worker')),
        ('houses_which', _row(14, None, 'stones', 6, 'houses', 'crate')),
    ]
    for name, row in inflection:
        add('unseen_inflection_seen_entities', name, row)

    # 5. Existing NEXUS-115 open-lexeme probes (seen entities/OOV predicates).
    for probe in probes115.open_lexeme_probes():
        gold = dict(probe['gold'])
        add('oov_predicates_seen_entities', probe['id'], gold)

    return cases
