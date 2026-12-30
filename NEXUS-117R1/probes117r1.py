"""NEXUS-117R1 category/subtype diagnostic probes and contract pairs."""

from corpus117r1 import (ITEM_CATEGORY, TYPE_CATEGORY, _row)
from probes115 import open_lexeme_probes as _open_lexeme_115


def _pair_row(template_index, owner, item, quantity, type_token, type_category,
              color_token, verb):
    return _row('study', template_index, owner, item, quantity,
                type_token, type_category, color_token, verb)


def contract_pairs117():
    """Fresh exact/fidelity pairs for sibling subtypes and categories."""
    locker = ('locker', '@container')
    bag = ('bag', '@container')
    cat = ('cat', '@animal')
    dog = ('dog', '@animal')
    box = ('box', '@container')
    return [
        dict(
            label='locker_vs_bag_positive',
            contrast='same frame, sibling container subtype',
            left=_pair_row(14, None, 'apples', '3', locker[0], locker[1], None, 'contains'),
            right=_pair_row(14, None, 'apples', '3', bag[0], bag[1], None, 'contains'),
            left_fidelity_token='locker', right_fidelity_token='bag',
        ),
        dict(
            label='locker_vs_bag_negative',
            contrast='manifest negative template, sibling container subtype',
            left=_pair_row(15, None, 'apples', '3', locker[0], locker[1], None, 'contain'),
            right=_pair_row(15, None, 'apples', '3', bag[0], bag[1], None, 'contain'),
            left_fidelity_token='locker', right_fidelity_token='bag',
        ),
        dict(
            label='cat_vs_dog_positive',
            contrast='same frame, sibling animal subtype',
            left=_pair_row(18, None, 'apples', '3', cat[0], cat[1], None, 'has'),
            right=_pair_row(18, None, 'apples', '3', dog[0], dog[1], None, 'has'),
            left_fidelity_token='cat', right_fidelity_token='dog',
        ),
        dict(
            label='cat_vs_dog_negative',
            contrast='manifest negative template, sibling animal subtype',
            left=_pair_row(19, None, 'apples', '3', cat[0], cat[1], None, 'have'),
            right=_pair_row(19, None, 'apples', '3', dog[0], dog[1], None, 'have'),
            left_fidelity_token='cat', right_fidelity_token='dog',
        ),
        dict(
            label='red_vs_blue_container',
            contrast='same subtype, color contrast',
            left=_pair_row(16, None, 'apples', '3', box[0], box[1], 'red', 'contains'),
            right=_pair_row(16, None, 'apples', '3', box[0], box[1], 'blue', 'contains'),
            left_fidelity_token='red', right_fidelity_token='blue',
        ),
        dict(
            label='apples_vs_pears_item',
            contrast='same frame, sibling fruit subtype item',
            left=_pair_row(14, None, 'apples', '3', box[0], box[1], None, 'contains'),
            right=_pair_row(14, None, 'pears', '3', box[0], box[1], None, 'contains'),
            left_fidelity_token='apples', right_fidelity_token='pears',
        ),
        dict(
            label='fruit_vs_object_item',
            contrast='same frame, different item category',
            left=_pair_row(14, None, 'apples', '3', box[0], box[1], None, 'contains'),
            right=_pair_row(14, None, 'books', '3', box[0], box[1], None, 'contains'),
            left_fidelity_token='apples', right_fidelity_token='books',
        ),
    ]


def open_lexeme_probes():
    """NEXUS-115 unseen predicate probes enriched with category supervision."""
    records = []
    for probe in _open_lexeme_115():
        gold = dict(probe['gold'])
        type_token = (gold.get('constraints') or {}).get('@type')
        gold['type_category'] = (TYPE_CATEGORY.get(type_token, '@none')
                                 if type_token else '@none')
        gold['item_category'] = ITEM_CATEGORY.get(gold.get('item', ''), '@object')
        records.append(dict(probe, gold=gold))
    return records
