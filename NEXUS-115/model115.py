"""NEXUS-115 open-predicate model: preserve OOV predicate n-grams while masking arguments."""

import torch
from torch.nn import functional as F

from nexus028r8_model import encode_ngrams, token_shape
from model110 import ROLES, realize_semantic
from model111r1 import beam_realize
from model113 import (CONSTRAINT_ATTRIBUTES, FACTORS113, Factor113,
                      constraint_values, semantic_key, tokenize)
from epistemic114 import frame_mismatch


def encode_parse115(model, raw_tokens):
    """Mask known argument/constraint words; keep shape and char n-grams for other OOV words."""
    if not raw_tokens:
        raw_tokens = ['@none']
    encoded_tokens, id_values, shape_values = [], [], []
    for word in raw_tokens:
        if word in model.entity_words:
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


class Factor115(Factor113):
    """Factor113 with argument-only masking and preserved predicate morphology."""

    def parse_parts(self, text):
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_parse115(self, raw)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words], dtype=torch.bool, device=self.device)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, memory, pad, pooled, ptr


def parse_metrics(model, rows, study_combos):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0, polarity=0,
                  arguments=0, parse_exact=0, constraints_exact=0,
                  novel_total=0, novel_parse_exact=0, seen_total=0, seen_parse_exact=0)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    confusions = {key: {} for key in factor_keys}
    attribute_stats = {
        attr: dict(total=0, correct=0, present_total=0, present_correct=0,
                   absent_total=0, absent_correct=0)
        for attr in CONSTRAINT_ATTRIBUTES
    }
    by_predicate_class = {}
    errors = []
    for row in rows:
        predicted = model.parse_factors(row['text'])
        gold = dict(row)
        novel = tuple(gold[k] for k in factor_keys) not in study_combos
        counts['intent'] += int(predicted['intent'] == gold['intent'])
        counts['relation'] += int(predicted['relation'] == gold['relation'])
        counts['structure'] += int(predicted['structure'] == gold['structure'])
        counts['polarity'] += int(predicted['polarity'] == gold['polarity'])
        for key in factor_keys:
            bucket = confusions[key].setdefault(gold[key], {})
            pred_value = predicted[key]
            bucket[pred_value] = bucket.get(pred_value, 0) + 1
        args_ok = all(predicted[role] == gold[role] for role in ROLES)
        counts['arguments'] += int(args_ok)
        gold_constraints = constraint_values(gold)
        pred_constraints = constraint_values(predicted)
        constraints_ok = all(pred_constraints[attr] == gold_constraints[attr]
                             for attr in CONSTRAINT_ATTRIBUTES)
        counts['constraints_exact'] += int(constraints_ok)
        for attr in CONSTRAINT_ATTRIBUTES:
            stats = attribute_stats[attr]
            gold_value = gold_constraints[attr]
            pred_value = pred_constraints[attr]
            stats['total'] += 1
            stats['correct'] += int(gold_value == pred_value)
            if gold_value is None:
                stats['absent_total'] += 1
                stats['absent_correct'] += int(pred_value is None)
            else:
                stats['present_total'] += 1
                stats['present_correct'] += int(pred_value == gold_value)
        exact = semantic_key(predicted) == semantic_key(gold)
        counts['parse_exact'] += int(exact)
        if novel:
            counts['novel_total'] += 1
            counts['novel_parse_exact'] += int(exact)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
        cls = row.get('predicate_class', 'unspecified')
        cb = by_predicate_class.setdefault(cls, dict(
            total=0, parse_exact=0, seen_total=0, seen_parse_exact=0,
            novel_total=0, novel_parse_exact=0, constraints_exact=0))
        cb['total'] += 1
        cb['parse_exact'] += int(exact)
        cb['constraints_exact'] += int(constraints_ok)
        if novel:
            cb['novel_total'] += 1
            cb['novel_parse_exact'] += int(exact)
        else:
            cb['seen_total'] += 1
            cb['seen_parse_exact'] += int(exact)
        if not exact and len(errors) < 16:
            errors.append(dict(
                text=row['text'], predicate_class=cls,
                gold={**{k: gold.get(k) for k in factor_keys}, **{r: gold.get(r) for r in ROLES},
                      'constraints': constraint_values(gold)},
                predicted={**{k: predicted.get(k) for k in factor_keys},
                           **{r: predicted.get(r) for r in ROLES},
                           'constraints': constraint_values(predicted)}))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'constraints_exact'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    for cb in by_predicate_class.values():
        cb['parse_exact_rate'] = cb['parse_exact'] / max(1, cb['total'])
        cb['seen_parse_exact_rate'] = cb['seen_parse_exact'] / max(1, cb['seen_total'])
        cb['novel_parse_exact_rate'] = cb['novel_parse_exact'] / max(1, cb['novel_total'])
    counts['confusions'] = confusions
    counts['attribute_stats'] = attribute_stats
    counts['by_predicate_class'] = by_predicate_class
    counts['errors_examples'] = errors
    return counts


@torch.no_grad()
def evaluate_beam(model, parser, rows, study_combos, width=16, max_len=32):
    model.eval()
    parser.eval()
    variants = ('greedy', 'beam_top_reverse', 'beam_verified', 'beam_faithful', 'beam_oracle')
    buckets = {
        name: dict(seen=0, novel=0, seen_total=0, novel_total=0)
        for name in variants
    }
    novel_details = []
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    for row in rows:
        gold = dict(row)
        novel = tuple(gold[k] for k in factor_keys) not in study_combos
        for bucket in buckets.values():
            if novel:
                bucket['novel_total'] += 1
            else:
                bucket['seen_total'] += 1
        greedy_tokens = realize_semantic(model, gold)
        greedy_text = ' '.join(greedy_tokens)
        greedy_pred = parser.parse_factors(greedy_text) if greedy_text else None
        greedy_ok = bool(greedy_pred) and semantic_key(greedy_pred) == semantic_key(gold)
        evaluated = []
        for candidate in beam_realize(model, row, width=width, max_len=max_len):
            text = candidate['text']
            pred = parser.parse_factors(text) if text else None
            exact = bool(pred) and semantic_key(pred) == semantic_key(gold)
            mismatch = frame_mismatch(gold['text'], text, gold) if text else 999
            evaluated.append(dict(
                text=text, tokens=candidate['tokens'], score=candidate['score'],
                exact=exact, frame_mismatch=mismatch,
                faithful=(exact and mismatch <= 1),
                predicted=({k: pred.get(k) for k in (*factor_keys, *ROLES)}
                           if pred else None),
                terminated=candidate['terminated']))
        top_reverse = evaluated[0] if evaluated else None
        verified = next((item for item in evaluated if item['exact']), None)
        faithful = next((item for item in evaluated if item['faithful']), None)
        if verified is None:
            verified = top_reverse
        oracle = any(item['exact'] for item in evaluated)
        flags = dict(
            greedy=greedy_ok,
            beam_top_reverse=bool(top_reverse and top_reverse['exact']),
            beam_verified=bool(verified and verified['exact']),
            beam_faithful=bool(faithful),
            beam_oracle=oracle)
        for name, ok in flags.items():
            key = 'novel' if novel else 'seen'
            buckets[name][key] += int(ok)
        if novel and len(novel_details) < 24:
            novel_details.append(dict(
                text=row['text'], gold={k: gold.get(k) for k in
                                        (*factor_keys, *ROLES)},
                greedy=dict(text=greedy_text, exact=greedy_ok),
                candidates=[dict(text=item['text'], score=item['score'],
                                 exact=item['exact'], frame_mismatch=item['frame_mismatch'],
                                 faithful=item['faithful'], predicted=item['predicted'])
                            for item in evaluated]))
    for bucket in buckets.values():
        total = bucket['seen_total'] + bucket['novel_total']
        bucket['total'] = total
        bucket['rate'] = (bucket['seen'] + bucket['novel']) / max(1, total)
        bucket['seen_rate'] = bucket['seen'] / max(1, bucket['seen_total'])
        bucket['novel_rate'] = bucket['novel'] / max(1, bucket['novel_total'])
    return dict(
        parse_active=parse_metrics(model, rows, study_combos),
        parse_teacher=parse_metrics(parser, rows, study_combos),
        realization=buckets,
        beam_width=width,
        novel_candidates=novel_details)
