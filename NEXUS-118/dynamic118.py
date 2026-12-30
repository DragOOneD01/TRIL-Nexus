"""NEXUS-118 inference-time dynamic entity-binding variants.

All variants operate on frozen NEXUS-115/116R1 checkpoints. No weights are
updated. Gold frames never enter mask proposal or parsing.

Variants:
  original:
      Stock NEXUS-115 `encode_parse115` using `model.entity_words`.
  closed_class_known_verbs:
      External Phase-3-style closed-class exclusion (function words from the
      template grammar + known verbs from corpus109r1.VERBS). Used as a
      diagnostic comparison, not as the primary solution.
  hybrid_structural:
      Generic structural mask proposal for the Semantic Contract v2 grammar:
      open-class words are normalized to @ent except the predicate token at
      the structural predicate position (the token before the numeric quantity
      when present; the final non-function lexical token for numeric-less
      how-many questions). This preserves OOV predicate shape/char n-grams.
"""

import torch

from nexus028r8_model import encode_ngrams, token_shape
from model110 import ROLES
from model113 import (CONSTRAINT_ATTRIBUTES, FACTORS113, tokenize)
from model115 import encode_parse115
import corpus113
import corpus109r1


PLACEHOLDERS = ('{owner}', '{item}', '{qty}', '{verb}', '{type}', '{color}')


def _template_function_words():
    words = set()
    for _relation, _intent, _structure, _polarity, pattern, _colored in corpus113.TEMPLATES113:
        text = pattern
        for placeholder in PLACEHOLDERS:
            text = text.replace(placeholder, ' ')
        words.update(tokenize(text))
    return frozenset(words)


def _known_verb_words():
    verbs = set()
    for values in corpus109r1.VERBS.values():
        verbs.update(values)
    return frozenset(verbs)


FUNCTION_WORDS = _template_function_words()
KNOWN_VERBS = _known_verb_words()


def mask_positions(raw_tokens, model=None, mode='hybrid_structural'):
    """Return token indices to normalize to @ent for the selected mode."""
    if mode == 'original':
        return {index for index, word in enumerate(raw_tokens)
                if model is not None and word in model.entity_words}
    if mode == 'closed_class_known_verbs':
        closed = FUNCTION_WORDS | KNOWN_VERBS
        return {index for index, word in enumerate(raw_tokens)
                if word not in closed and not word.startswith('@')}
    if mode == 'hybrid_structural':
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
        return {index for index, word in enumerate(raw_tokens)
                if index not in predicate
                and word not in FUNCTION_WORDS
                and not word.startswith('@')}
    raise ValueError(f'Unknown mask mode: {mode}')


def encode_with_mask(model, raw_tokens, mask_set):
    """Mirror encode_parse115, normalizing selected positions to @ent."""
    if not raw_tokens:
        raw_tokens = ['@none']
    encoded_tokens, id_values, shape_values = [], [], []
    for index, word in enumerate(raw_tokens):
        if index in mask_set:
            encoded_tokens.append('@ent')
            id_values.append(1)
            shape_values.append(1)
        else:
            encoded_tokens.append(word)
            id_values.append(model.ids.get(word, 1))
            shape_values.append(token_shape(word))
    ids = torch.tensor([id_values], device=model.device)
    shapes = torch.tensor([shape_values], device=model.device)
    grams, offsets = encode_ngrams([encoded_tokens], len(encoded_tokens), model.device)
    context = torch.zeros((1, model.net.academy_dim), device=model.device)
    memory, pad = model.net.encode(ids, shapes, grams, offsets, context)
    return raw_tokens, memory, pad


def parse_with_encode(model, text, encode_fn):
    """Replicate Factor115.parse_factors with a pluggable encoder."""
    model.eval()
    with torch.no_grad():
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_fn(model, raw)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words],
            dtype=torch.bool, device=model.device)
        ptr = (model.role_queries @ memory[0].T) * (model.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, model.none_logits[:, None]], dim=1)
        reps, _ = model.factor_representation(memory, pad)
        output = dict(text=text)
        for index, (key, labels) in enumerate(FACTORS113):
            output[key] = labels[int(model.heads[index](reps[index]).argmax())]
        for role_index, role in enumerate(ROLES):
            position = int(ptr[role_index].argmax())
            output[role] = '@none' if position == len(words) else words[position]
        constraint_reps, _, constraint_ptr = model.constraint_representation(memory, pad)
        presence_logits = [
            head(constraint_reps[index])
            for index, head in enumerate(model.constraint_presence_heads)
        ]
        constraints = {}
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            present = int(presence_logits[index].argmax()) == 1
            if present:
                position = int(constraint_ptr[index].argmax())
                constraints[attr] = (words[position]
                                     if position < len(words) else None)
            else:
                constraints[attr] = None
        output['constraints'] = constraints
        return output


VARIANTS = ('original', 'closed_class_known_verbs', 'hybrid_structural')


def parse_variant(model, text, variant):
    if variant == 'original':
        return model.parse_factors(text), None
    raw = tokenize(text) or ['@none']
    mask_set = mask_positions(raw, model=model, mode=variant)
    frame = parse_with_encode(model, text,
                              lambda m, r: encode_with_mask(m, r, mask_set))
    return frame, sorted(mask_set)


def evaluate_variant(model, cases, variant, semantic_key):
    """Evaluate one variant on frozen cases; gold is scoring-only."""
    records = []
    by_category = {}
    for case in cases:
        frame, masked = parse_variant(model, case['text'], variant)
        exact = semantic_key(frame) == semantic_key(case['gold'])
        record = dict(
            id=case['id'], source_id=case['source_id'],
            category=case['category'], text=case['text'],
            variant=variant, exact=bool(exact),
            masked=masked,
            predicted=frame,
            gold=case['gold'],
            note=case['note'],
        )
        records.append(record)
        bucket = by_category.setdefault(case['category'], dict(
            total=0, exact=0, failures=[]))
        bucket['total'] += 1
        bucket['exact'] += int(exact)
        if not exact and len(bucket['failures']) < 6:
            bucket['failures'].append(case['id'])
    total = len(records)
    exact_total = sum(record['exact'] for record in records)
    for bucket in by_category.values():
        bucket['rate'] = bucket['exact'] / max(1, bucket['total'])
    return dict(
        total=total,
        exact=exact_total,
        rate=exact_total / max(1, total),
        by_category=dict(sorted(by_category.items())),
        records=records,
    )
