"""NEXUS-129 mask variants and causal ablations over frozen NEXUS-118 variants.

Reuses NEXUS-118 dynamic binding read-only; adds:
- hybrid_mask_predicate_too: hybrid structural masking but predicate also @ent;
- raw_no_mask: encode raw tokens without any normalization.
No gold frames enter mask proposal or prediction.
"""

from dynamic118 import (
    FUNCTION_WORDS, VARIANTS as BASE_VARIANTS, encode_with_mask,
    mask_positions, parse_with_encode,
)
from model113 import tokenize


VARIANTS129 = ('original', 'closed_class_known_verbs', 'hybrid_structural',
               'hybrid_mask_predicate_too', 'raw_no_mask')


def predicate_positions(raw_tokens):
    predicate = set()
    numeric = [index for index, word in enumerate(raw_tokens) if word.isdigit()]
    if len(numeric) == 1:
        quantity_index = numeric[0]
        if quantity_index > 0:
            candidate = raw_tokens[quantity_index - 1]
            if candidate not in FUNCTION_WORDS and not candidate.startswith('@'):
                predicate.add(quantity_index - 1)
    elif not numeric:
        for index in range(len(raw_tokens) - 1, -1, -1):
            word = raw_tokens[index]
            if word not in FUNCTION_WORDS and not word.startswith('@'):
                predicate.add(index)
                break
    return predicate


def mask_positions_129(raw_tokens, model, variant):
    if variant in BASE_VARIANTS:
        return mask_positions(raw_tokens, model=model, mode=variant)
    if variant == 'hybrid_mask_predicate_too':
        return (mask_positions(raw_tokens, model=model, mode='hybrid_structural')
                | predicate_positions(raw_tokens))
    if variant == 'raw_no_mask':
        return set()
    raise ValueError(f'Unknown NEXUS-129 variant: {variant}')


def parse_variant_129(model, text, variant):
    if variant == 'original':
        return model.parse_factors(text), None
    raw = tokenize(text) or ['@none']
    mask_set = mask_positions_129(raw, model=model, variant=variant)
    frame = parse_with_encode(
        model, text, lambda m, r: encode_with_mask(m, r, mask_set))
    return frame, sorted(mask_set)


def evaluate_variant_129(model, cases, variant, semantic_key):
    records = []
    by_category = {}
    for case in cases:
        frame, masked = parse_variant_129(model, case['text'], variant)
        exact = semantic_key(frame) == semantic_key(case['gold'])
        record = dict(
            id=case['id'], source_id=case['source_id'],
            category=case['category'], text=case['text'],
            pair_id=case.get('pair_id'), contrast=case.get('contrast'),
            variant=variant, exact=bool(exact), masked=masked,
            predicted=frame, gold=case['gold'], note=case.get('note'),
        )
        records.append(record)
        bucket = by_category.setdefault(case['category'], dict(
            total=0, exact=0, failures=[]))
        bucket['total'] += 1
        bucket['exact'] += int(exact)
        if not exact and len(bucket['failures']) < 6:
            bucket['failures'].append(case['id'])
    for bucket in by_category.values():
        bucket['rate'] = bucket['exact'] / max(1, bucket['total'])
    total = len(records)
    exact_total = sum(record['exact'] for record in records)
    return dict(
        total=total,
        exact=exact_total,
        rate=exact_total / max(1, total),
        by_category=dict(sorted(by_category.items())),
        records=records,
    )
