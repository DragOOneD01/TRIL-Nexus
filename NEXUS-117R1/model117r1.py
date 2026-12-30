"""NEXUS-117R1 hierarchical type model.

Same compact 128x2 Factor115 transducer plus two small auxiliary heads that
learn the shared category of raw type/item tokens while the existing parse
and copy/pointer heads preserve exact subtype identity.

Revision fix: category-rate aliases are emitted by parse_metrics so training
selection and cold-exam gates can read the same metric names consistently.
"""

import torch
from torch import nn
from torch.nn import functional as F

from nexus028r8_model import encode_ngrams, token_shape
from model110 import ROLES, realize_semantic
from model111r1 import beam_realize
from model113 import (CONSTRAINT_ATTRIBUTES, FACTORS113, constraint_values,
                      semantic_key as _old_semantic_key, tokenize as tokenize113)
from model115 import Factor115
from epistemic114r1 import frame_mismatch

TYPE_CATEGORY_LABELS = ('@container', '@person', '@animal', '@none')
ITEM_CATEGORY_LABELS = ('@fruit', '@object')
CATEGORY_WEIGHT = 0.25


def tokenize(text):
    return tokenize113(text)


def semantic_key(row):
    return (*_old_semantic_key(row),
            row.get('type_category', '@none'),
            row.get('item_category', '@object'))


class Factor117(Factor115):
    """Factor115 plus learned type/item category supervision on raw tokens."""

    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        dim = self.net.dim
        width = self.net.academy_dim
        self.type_category_head = nn.Linear(dim, len(TYPE_CATEGORY_LABELS))
        self.item_category_head = nn.Linear(dim, len(ITEM_CATEGORY_LABELS))
        self.type_category_embed = nn.Parameter(
            torch.randn(len(TYPE_CATEGORY_LABELS), width) * 0.02)
        self.item_category_embed = nn.Parameter(
            torch.randn(len(ITEM_CATEGORY_LABELS), width) * 0.02)

    def factor_context(self, row):
        base = super().factor_context(row)
        type_index = TYPE_CATEGORY_LABELS.index(
            row.get('type_category', '@none'))
        item_index = ITEM_CATEGORY_LABELS.index(
            row.get('item_category', '@object'))
        return base + self.type_category_embed[type_index] + \
            self.item_category_embed[item_index]

    def raw_token_features(self, words):
        """Lexical+shape+char-ngram features of the raw surface tokens."""
        if not words:
            words = ['@none']
        ids = torch.tensor([[self.ids.get(word, 1) for word in words]],
                           device=self.device)
        shapes = torch.tensor([[token_shape(word) for word in words]],
                              device=self.device)
        grams, offsets = encode_ngrams([words], len(words), self.device)
        ngram = self.net.ngrams(grams, offsets).view(1, len(words), self.net.dim)
        return self.net.word(ids) + self.net.shape(shapes) + ngram

    def category_logits(self, words, ptr, constraint_ptr):
        raw = self.raw_token_features(words)[0]
        type_index = CONSTRAINT_ATTRIBUTES.index('@type')
        type_weights = F.softmax(constraint_ptr[type_index][:len(words)], dim=0)
        type_rep = type_weights @ raw
        type_logits = self.type_category_head(type_rep)
        item_index = ROLES.index('item')
        item_weights = F.softmax(ptr[item_index][:len(words)], dim=0)
        item_rep = item_weights @ raw
        item_logits = self.item_category_head(item_rep)
        return type_logits, item_logits, type_rep, item_rep

    def forward_parts(self, row):
        words, memory, pad, pooled, ptr = self.parse_parts(row['text'])
        reps, attention = self.factor_representation(memory, pad)
        logits = [head(reps[index]) for index, head in enumerate(self.heads)]
        losses = []
        for index, (key, labels) in enumerate(FACTORS113):
            target = labels.index(row[key])
            losses.append(F.cross_entropy(
                logits[index][None],
                torch.tensor([target], device=self.device)))
        losses.extend(self.role_losses(words, ptr, row))
        constraint_reps, constraint_attention, constraint_ptr = \
            self.constraint_representation(memory, pad)
        presence_logits = [
            head(constraint_reps[index])
            for index, head in enumerate(self.constraint_presence_heads)
        ]
        gold_constraints = constraint_values(row)
        for index, attr in enumerate(CONSTRAINT_ATTRIBUTES):
            value = gold_constraints[attr]
            present = 1 if value is not None else 0
            losses.append(F.cross_entropy(
                presence_logits[index][None],
                torch.tensor([present], device=self.device)))
            logp = F.log_softmax(constraint_ptr[index], dim=-1)
            if value is None:
                losses.append(-logp[len(words)])
            else:
                positions = [pos for pos, word in enumerate(words) if word == value]
                if positions:
                    losses.append(-torch.logsumexp(logp[positions], dim=0))
                else:
                    losses.append(-logp[len(words)])
        type_logits, item_logits, type_rep, item_rep = \
            self.category_logits(words, ptr, constraint_ptr)
        type_target = TYPE_CATEGORY_LABELS.index(row.get('type_category', '@none'))
        item_target = ITEM_CATEGORY_LABELS.index(row.get('item_category', '@object'))
        type_loss = F.cross_entropy(
            type_logits[None], torch.tensor([type_target], device=self.device))
        item_loss = F.cross_entropy(
            item_logits[None], torch.tensor([item_target], device=self.device))
        base_loss = torch.stack(losses).mean()
        total = base_loss + CATEGORY_WEIGHT * (type_loss + item_loss)
        return dict(
            loss=total,
            base_loss=base_loss,
            reps=reps,
            constraint_reps=constraint_reps,
            constraint_attention=constraint_attention,
            logits=logits,
            constraint_logits=presence_logits,
            constraint_ptr=constraint_ptr,
            type_rep=type_rep,
            item_rep=item_rep,
            type_logits=type_logits,
            item_logits=item_logits,
            type_category=row.get('type_category', '@none'),
            item_category=row.get('item_category', '@object'),
        )

    def parse_factors(self, text):
        self.eval()
        with torch.no_grad():
            words, memory, pad, pooled, ptr = self.parse_parts(text)
            reps, _ = self.factor_representation(memory, pad)
            output = dict(text=text)
            for index, (key, labels) in enumerate(FACTORS113):
                output[key] = labels[int(self.heads[index](reps[index]).argmax())]
            for role_index, role in enumerate(ROLES):
                position = int(ptr[role_index].argmax())
                output[role] = '@none' if position == len(words) else words[position]
            constraint_reps, _, constraint_ptr = self.constraint_representation(memory, pad)
            presence_logits = [
                head(constraint_reps[index])
                for index, head in enumerate(self.constraint_presence_heads)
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
            type_logits, item_logits, _, _ = \
                self.category_logits(words, ptr, constraint_ptr)
            output['type_category'] = (
                TYPE_CATEGORY_LABELS[int(type_logits.argmax())]
                if constraints.get('@type') is not None else '@none')
            output['item_category'] = ITEM_CATEGORY_LABELS[int(item_logits.argmax())]
            output['constraints'] = constraints
            return output


def _summary(prediction):
    if not prediction:
        return None
    out = {key: prediction.get(key) for key in
           ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity',
            'type_category', 'item_category')}
    out['constraints'] = constraint_values(prediction)
    return out


def parse_metrics(model, rows, study_combos):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0, polarity=0,
                  arguments=0, parse_exact=0, constraints_exact=0,
                  type_category_exact=0, item_category_exact=0,
                  novel_total=0, novel_parse_exact=0, novel_constraints_exact=0,
                  novel_type_category_exact=0, novel_item_category_exact=0,
                  seen_total=0, seen_parse_exact=0, seen_constraints_exact=0,
                  seen_type_category_exact=0, seen_item_category_exact=0)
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
        type_ok = predicted.get('type_category', '@none') == gold.get('type_category', '@none')
        item_ok = predicted.get('item_category', '@object') == gold.get('item_category', '@object')
        counts['type_category_exact'] += int(type_ok)
        counts['item_category_exact'] += int(item_ok)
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
        cls = row.get('predicate_class', 'unspecified')
        cb = by_predicate_class.setdefault(cls, dict(
            total=0, parse_exact=0, seen_total=0, seen_parse_exact=0,
            novel_total=0, novel_parse_exact=0, constraints_exact=0,
            type_category_exact=0, item_category_exact=0))
        cb['total'] += 1
        cb['parse_exact'] += int(exact)
        cb['constraints_exact'] += int(constraints_ok)
        cb['type_category_exact'] += int(type_ok)
        cb['item_category_exact'] += int(item_ok)
        if novel:
            cb['novel_total'] += 1
            cb['novel_parse_exact'] += int(exact)
        else:
            cb['seen_total'] += 1
            cb['seen_parse_exact'] += int(exact)
        if novel:
            counts['novel_total'] += 1
            counts['novel_parse_exact'] += int(exact)
            counts['novel_constraints_exact'] += int(constraints_ok)
            counts['novel_type_category_exact'] += int(type_ok)
            counts['novel_item_category_exact'] += int(item_ok)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
            counts['seen_constraints_exact'] += int(constraints_ok)
            counts['seen_type_category_exact'] += int(type_ok)
            counts['seen_item_category_exact'] += int(item_ok)
        if not exact and len(errors) < 16:
            errors.append(dict(
                text=row['text'],
                gold=_summary(gold),
                predicted=_summary(predicted)))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'constraints_exact',
                'type_category_exact', 'item_category_exact'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['novel_constraints_exact_rate'] = counts['novel_constraints_exact'] / max(1, counts['novel_total'])
    counts['novel_type_category_exact_rate'] = counts['novel_type_category_exact'] / max(1, counts['novel_total'])
    counts['novel_item_category_exact_rate'] = counts['novel_item_category_exact'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    counts['seen_constraints_exact_rate'] = counts['seen_constraints_exact'] / max(1, counts['seen_total'])
    counts['seen_type_category_exact_rate'] = counts['seen_type_category_exact'] / max(1, counts['seen_total'])
    counts['seen_item_category_exact_rate'] = counts['seen_item_category_exact'] / max(1, counts['seen_total'])
    # Short aliases used by selection and cold-exam gates.
    for prefix in ('', 'novel_', 'seen_'):
        counts[prefix + 'type_category_rate'] = counts[prefix + 'type_category_exact_rate']
        counts[prefix + 'item_category_rate'] = counts[prefix + 'item_category_exact_rate']
    for cb in by_predicate_class.values():
        cb['parse_exact_rate'] = cb['parse_exact'] / max(1, cb['total'])
        cb['seen_parse_exact_rate'] = cb['seen_parse_exact'] / max(1, cb['seen_total'])
        cb['novel_parse_exact_rate'] = cb['novel_parse_exact'] / max(1, cb['novel_total'])
        cb['constraints_exact_rate'] = cb['constraints_exact'] / max(1, cb['total'])
        cb['type_category_exact_rate'] = cb['type_category_exact'] / max(1, cb['total'])
        cb['item_category_exact_rate'] = cb['item_category_exact'] / max(1, cb['total'])
    counts['by_predicate_class'] = by_predicate_class
    counts['confusions'] = confusions
    counts['attribute_stats'] = attribute_stats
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
                predicted=_summary(pred),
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
                text=row['text'], gold=_summary(gold),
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
