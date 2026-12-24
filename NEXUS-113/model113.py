"""NEXUS-113 Semantic Contract v2 model with generic entity constraints."""

import re

import torch
from torch import nn
from torch.nn import functional as F

from language093 import masked
from corpus113 import (CONSTRAINT_ATTRIBUTES, INTENTS, POLARITIES, RELATIONS,
                       STRUCTURES, combo)
from model110 import (Base110, ROLES, encode_source, realize_semantic,
                      reverse_loss, semantic_key as _old_semantic_key)
from model111r1 import beam_realize


TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")
BASE_CONTROLS113 = (
    '@pad', '@unk', '@start', '@end', '@none', '@constraint',
    *CONSTRAINT_ATTRIBUTES,
    '@intent', '@relation', '@structure', '@polarity',
    '@owner', '@item', '@quantity',
)
FACTORS113 = (
    ('intent', INTENTS),
    ('relation', RELATIONS),
    ('structure', STRUCTURES),
    ('polarity', POLARITIES),
)


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def combo_token(index):
    return f'@combo{index}'


def build_vocabulary(rows, combos):
    controls = list(BASE_CONTROLS113) + [
        *INTENTS, *RELATIONS, *STRUCTURES, *POLARITIES,
        *[combo_token(i) for i in range(len(combos))],
    ]
    words = set()
    for row in rows:
        words.update(tokenize(row['text']))
    return [*controls, *sorted(words - set(controls))]


def constraint_values(row):
    raw = row.get('constraints') or {}
    return {attr: (raw.get(attr) if raw.get(attr) not in (None, '@none') else None)
            for attr in CONSTRAINT_ATTRIBUTES}


def entity_vocabulary(rows):
    words = set()
    for row in rows:
        for role in ROLES:
            value = row.get(role)
            if value and value != '@none':
                words.update(tokenize(value))
        for value in constraint_values(row).values():
            if value is not None:
                words.update(tokenize(value))
    return sorted(words)


def semantic_key(row):
    return (
        row['intent'], row['relation'], row['structure'], row['polarity'],
        row['owner'], row['item'], row['quantity'],
        tuple((attr, constraint_values(row)[attr]) for attr in CONSTRAINT_ATTRIBUTES),
    )


def _summary(prediction):
    if not prediction:
        return None
    out = {key: prediction.get(key) for key in
           ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')}
    out['constraints'] = constraint_values(prediction)
    return out


class Factor113(Base110):
    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        dim = self.net.dim
        width = self.net.academy_dim
        self.factor_queries = nn.Parameter(torch.randn(len(FACTORS113), dim) * 0.02)
        self.heads = nn.ModuleList([
            nn.Linear(dim, len(labels)) for _, labels in FACTORS113
        ])
        self.factor_embeds = nn.ModuleList([
            nn.Embedding(len(labels), width) for _, labels in FACTORS113
        ])
        self.constraint_queries = nn.Parameter(
            torch.randn(len(CONSTRAINT_ATTRIBUTES), dim) * 0.02)
        self.constraint_none_logits = nn.Parameter(
            torch.zeros(len(CONSTRAINT_ATTRIBUTES)))
        self.constraint_presence_heads = nn.ModuleList([
            nn.Linear(dim, 2) for _ in CONSTRAINT_ATTRIBUTES
        ])

    def factor_representation(self, memory, pad):
        mask = ~pad[0]
        logits = (self.factor_queries @ memory[0].T) * (self.net.dim ** -0.5)
        logits = logits.masked_fill(~mask[None, :], -1e9)
        attention = F.softmax(logits, dim=-1)
        reps = attention @ memory[0]
        return reps, attention

    def constraint_representation(self, memory, pad):
        mask = ~pad[0]
        logits = (self.constraint_queries @ memory[0].T) * (self.net.dim ** -0.5)
        logits = logits.masked_fill(~mask[None, :], -1e9)
        attention = F.softmax(logits, dim=-1)
        reps = attention @ memory[0]
        ptr = torch.cat([logits, self.constraint_none_logits[:, None]], dim=1)
        return reps, attention, ptr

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
        return dict(
            loss=torch.stack(losses).mean(), reps=reps,
            constraint_reps=constraint_reps,
            constraint_attention=constraint_attention,
            logits=logits, constraint_logits=presence_logits,
            constraint_ptr=constraint_ptr)

    def forward_loss(self, row):
        return self.forward_parts(row)['loss']

    def factor_context(self, row):
        parts = []
        for index, (key, labels) in enumerate(FACTORS113):
            value = torch.tensor([labels.index(row[key])], device=self.device)
            parts.append(self.factor_embeds[index](value))
        return torch.stack(parts, dim=0).sum(dim=0)

    def semantic_tokens(self, row):
        values = constraint_values(row)
        tokens = ['@intent', row['intent'], '@relation', row['relation'],
                  '@structure', row['structure'], '@polarity', row['polarity'],
                  '@owner', row['owner'], '@item', row['item'],
                  '@quantity', row['quantity']]
        for attr in CONSTRAINT_ATTRIBUTES:
            value = values[attr]
            tokens.extend(['@constraint', attr, value if value is not None else '@none'])
        return tokens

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
            output['constraints'] = constraints
            return output


def parse_metrics(model, rows, study_combos):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0, polarity=0,
                  arguments=0, parse_exact=0, constraints_exact=0,
                  novel_total=0, novel_parse_exact=0, novel_constraints_exact=0,
                  seen_total=0, seen_parse_exact=0, seen_constraints_exact=0)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    confusions = {key: {} for key in factor_keys}
    attribute_stats = {
        attr: dict(total=0, correct=0, present_total=0, present_correct=0,
                   absent_total=0, absent_correct=0)
        for attr in CONSTRAINT_ATTRIBUTES
    }
    errors = []
    for row in rows:
        predicted = model.parse_factors(row['text'])
        gold = dict(row)
        novel = combo(gold) not in study_combos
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
            counts['novel_constraints_exact'] += int(constraints_ok)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
            counts['seen_constraints_exact'] += int(constraints_ok)
        if not exact and len(errors) < 12:
            errors.append(dict(
                text=row['text'],
                gold=_summary(gold),
                predicted=_summary(predicted)))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'constraints_exact'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['novel_constraints_exact_rate'] = counts['novel_constraints_exact'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    counts['seen_constraints_exact_rate'] = counts['seen_constraints_exact'] / max(1, counts['seen_total'])
    counts['confusions'] = confusions
    counts['attribute_stats'] = attribute_stats
    counts['errors_examples'] = errors
    return counts


@torch.no_grad()
def evaluate_beam(model, parser, rows, study_combos, width=16, max_len=32):
    model.eval()
    parser.eval()
    variants = ('greedy', 'beam_top_reverse', 'beam_verified', 'beam_oracle')
    buckets = {
        name: dict(seen=0, novel=0, seen_total=0, novel_total=0)
        for name in variants
    }
    novel_details = []
    keys = ('intent', 'relation', 'structure', 'polarity', 'owner', 'item', 'quantity')
    for row in rows:
        gold = dict(row)
        novel = combo(gold) not in study_combos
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
            evaluated.append(dict(
                text=text, tokens=candidate['tokens'], score=candidate['score'],
                exact=exact, predicted=_summary(pred),
                terminated=candidate['terminated']))
        top_reverse = evaluated[0] if evaluated else None
        verified = next((item for item in evaluated if item['exact']), None)
        if verified is None:
            verified = top_reverse
        oracle = any(item['exact'] for item in evaluated)
        flags = dict(
            greedy=greedy_ok,
            beam_top_reverse=bool(top_reverse and top_reverse['exact']),
            beam_verified=bool(verified and verified['exact']),
            beam_oracle=oracle)
        for name, ok in flags.items():
            key = 'novel' if novel else 'seen'
            buckets[name][key] += int(ok)
        if novel and len(novel_details) < 24:
            novel_details.append(dict(
                text=row['text'],
                gold=_summary(gold),
                greedy=dict(text=greedy_text, exact=greedy_ok),
                candidates=[dict(text=item['text'], score=item['score'],
                                 exact=item['exact'], predicted=item['predicted'],
                                 terminated=item['terminated'])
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
