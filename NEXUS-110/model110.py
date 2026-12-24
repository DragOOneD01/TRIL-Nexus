"""NEXUS-110 disentangled factorized translator with entity masking.

The parse path excludes lexical identity of owner/item/quantity tokens so that
factor heads must use structural cues.  Factor heads read factor-specific
attention pools over the 128x2 encoder memory, while reverse realization keeps
the additive factor context from NEXUS-109.  The flat baseline keeps one joint
combination head and shares the same entity masking.
"""

import re

import torch
from torch import nn
from torch.nn import functional as F

from language093 import masked
from nexus028r8_model import encode_ngrams, token_shape
from nexus028r9_model import TransducerR9, pointer_marginal_loss
from corpus110 import (INTENTS, POLARITIES, RELATIONS, STRUCTURES, combo)


TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")
ROLES = ('owner', 'item', 'quantity')
BASE_CONTROLS = ('@pad', '@unk', '@start', '@end', '@none', '@combo',
                 '@intent', '@relation', '@structure', '@polarity',
                 '@owner', '@item', '@quantity')
FACTORS = (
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
    controls = list(BASE_CONTROLS) + [
        *INTENTS, *RELATIONS, *STRUCTURES, *POLARITIES,
        *[combo_token(i) for i in range(len(combos))],
    ]
    words = set()
    for row in rows:
        words.update(tokenize(row['text']))
    return [*controls, *sorted(words - set(controls))]


def entity_vocabulary(rows):
    words = set()
    for row in rows:
        for role in ROLES:
            value = row.get(role)
            if value and value != '@none':
                words.update(tokenize(value))
    return sorted(words)


def encode_source(model, raw_tokens, context=None):
    """Unmasked encoder used for reverse realization; arguments remain copyable."""
    if not raw_tokens:
        raw_tokens = ['@none']
    ids = torch.tensor([[model.ids.get(word, 1) for word in raw_tokens]],
                       device=model.device)
    shapes = torch.tensor([[token_shape(word) for word in raw_tokens]],
                          device=model.device)
    grams, offsets = encode_ngrams([raw_tokens], len(raw_tokens), model.device)
    if context is None:
        context = torch.zeros((1, model.net.academy_dim), device=model.device)
    elif context.dim() == 1:
        context = context[None]
    memory, pad = model.net.encode(ids, shapes, grams, offsets, context)
    return raw_tokens, memory, pad


def encode_parse(model, raw_tokens):
    """Mask known entity tokens and every OOV token to one generic placeholder."""
    if not raw_tokens:
        raw_tokens = ['@none']
    encoded_tokens, id_values, shape_values = [], [], []
    for word in raw_tokens:
        hidden = (word in model.entity_words) or (word not in model.ids)
        if hidden:
            encoded_tokens.append('@ent')
            id_values.append(1)
            shape_values.append(1)
        else:
            encoded_tokens.append(word)
            id_values.append(model.ids[word])
            shape_values.append(token_shape(word))
    ids = torch.tensor([id_values], device=model.device)
    shapes = torch.tensor([shape_values], device=model.device)
    grams, offsets = encode_ngrams([encoded_tokens], len(encoded_tokens), model.device)
    context = torch.zeros((1, model.net.academy_dim), device=model.device)
    memory, pad = model.net.encode(ids, shapes, grams, offsets, context)
    return raw_tokens, memory, pad


class Base110(nn.Module):
    def __init__(self, vocabulary, academy):
        super().__init__()
        self.vocab = vocabulary
        self.ids = {word: index for index, word in enumerate(vocabulary)}
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        dim = self.net.dim
        self.role_queries = nn.Parameter(torch.randn(len(ROLES), dim) * 0.02)
        self.none_logits = nn.Parameter(torch.zeros(len(ROLES)))
        self.entity_words = set()

    @property
    def device(self):
        return self.net.word.weight.device

    def parse_parts(self, text):
        raw = tokenize(text) or ['@none']
        words, memory, pad = encode_parse(self, raw)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words],
            dtype=torch.bool, device=self.device)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, memory, pad, pooled, ptr

    def role_losses(self, words, ptr, row):
        losses = []
        for role_index, role in enumerate(ROLES):
            value = row.get(role, '@none')
            logp = F.log_softmax(ptr[role_index], dim=-1)
            if value == '@none' or value is None:
                losses.append(-logp[len(words)])
            else:
                positions = [index for index, word in enumerate(words) if word == value]
                if positions:
                    losses.append(-torch.logsumexp(logp[positions], dim=0))
                else:
                    losses.append(-logp[len(words)])
        return losses


class Factor110(Base110):
    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        dim = self.net.dim
        width = self.net.academy_dim
        self.factor_queries = nn.Parameter(torch.randn(len(FACTORS), dim) * 0.02)
        self.heads = nn.ModuleList([
            nn.Linear(dim, len(labels)) for _, labels in FACTORS
        ])
        self.factor_embeds = nn.ModuleList([
            nn.Embedding(len(labels), width) for _, labels in FACTORS
        ])

    def factor_representation(self, memory, pad):
        mask = ~pad[0]
        logits = (self.factor_queries @ memory[0].T) * (self.net.dim ** -0.5)
        logits = logits.masked_fill(~mask[None, :], -1e9)
        attention = F.softmax(logits, dim=-1)
        reps = attention @ memory[0]
        return reps, attention

    def forward_parts(self, row):
        words, memory, pad, pooled, ptr = self.parse_parts(row['text'])
        reps, attention = self.factor_representation(memory, pad)
        logits = [head(reps[index]) for index, head in enumerate(self.heads)]
        losses = []
        for index, (key, labels) in enumerate(FACTORS):
            target = labels.index(row[key])
            losses.append(F.cross_entropy(
                logits[index][None],
                torch.tensor([target], device=self.device)))
        losses.extend(self.role_losses(words, ptr, row))
        return dict(loss=torch.stack(losses).mean(), reps=reps,
                    attention=attention, logits=logits)

    def forward_loss(self, row):
        return self.forward_parts(row)['loss']

    def factor_context(self, row):
        parts = []
        for index, (key, labels) in enumerate(FACTORS):
            value = torch.tensor([labels.index(row[key])], device=self.device)
            parts.append(self.factor_embeds[index](value))
        return torch.stack(parts, dim=0).sum(dim=0)

    def semantic_tokens(self, row):
        return ['@intent', row['intent'], '@relation', row['relation'],
                '@structure', row['structure'], '@polarity', row['polarity'],
                '@owner', row['owner'], '@item', row['item'],
                '@quantity', row['quantity']]

    def parse_factors(self, text):
        self.eval()
        with torch.no_grad():
            words, memory, pad, pooled, ptr = self.parse_parts(text)
            reps, _ = self.factor_representation(memory, pad)
            output = dict(text=text)
            for index, (key, labels) in enumerate(FACTORS):
                output[key] = labels[int(self.heads[index](reps[index]).argmax())]
            for role_index, role in enumerate(ROLES):
                position = int(ptr[role_index].argmax())
                output[role] = '@none' if position == len(words) else words[position]
            return output


class Flat110(Base110):
    def __init__(self, vocabulary, academy, combos):
        super().__init__(vocabulary, academy)
        self.combos = [tuple(item) for item in combos]
        self.combo_ids = {item: index for index, item in enumerate(self.combos)}
        self.combo_head = nn.Linear(self.net.dim, len(self.combos))

    def forward_parts(self, row):
        words, memory, pad, pooled, ptr = self.parse_parts(row['text'])
        logit = self.combo_head(pooled)
        losses = [F.cross_entropy(
            logit[None],
            torch.tensor([self.combo_ids[combo(row)]], device=self.device))]
        losses.extend(self.role_losses(words, ptr, row))
        return dict(loss=torch.stack(losses).mean(), reps=pooled[None],
                    logits=[logit])

    def forward_loss(self, row):
        return self.forward_parts(row)['loss']

    def semantic_tokens(self, row):
        index = self.combo_ids.get(combo(row))
        if index is None:
            return None
        return ['@combo', combo_token(index), '@owner', row['owner'],
                '@item', row['item'], '@quantity', row['quantity']]

    def parse_factors(self, text):
        self.eval()
        with torch.no_grad():
            words, memory, pad, pooled, ptr = self.parse_parts(text)
            intent, relation, structure, polarity = self.combos[
                int(self.combo_head(pooled).argmax())]
            output = dict(text=text, intent=intent, relation=relation,
                          structure=structure, polarity=polarity)
            for role_index, role in enumerate(ROLES):
                position = int(ptr[role_index].argmax())
                output[role] = '@none' if position == len(words) else words[position]
            return output


def reverse_loss(model, row):
    source = model.semantic_tokens(row)
    if source is None:
        return model.net.word.weight.new_zeros(())
    context = model.factor_context(row) if hasattr(model, 'factor_context') else None
    target = tokenize(row['text'])
    words, memory, pad = encode_source(model, source, context)
    vocab_size = len(model.vocab)
    target_words = [*target, '@end']
    prefix = [model.ids['@start']]
    vocab_targets, copy_flags = [], []
    matrix = torch.zeros((len(target_words), len(words)), dtype=torch.bool,
                         device=model.device)
    for index, word in enumerate(target_words):
        hits = [pos for pos, value in enumerate(words)
                if not value.startswith('@') and value == word]
        use_copy = (not word.startswith('@')) and (bool(hits) or word not in model.ids)
        if use_copy and not hits:
            use_copy = False
        vocab_targets.append(model.ids.get(word, 1))
        copy_flags.append(use_copy)
        if hits:
            for pos in hits:
                matrix[index, pos] = True
        prefix.append(vocab_size + hits[0] if use_copy else model.ids.get(word, 1))
    prefix_tensor = torch.tensor([prefix[:-1]], device=model.device)
    raw = model.net.decode(memory, pad, prefix_tensor)[0]
    rows = []
    for index in range(len(target_words)):
        rows.append(masked(model, raw[index], words, '@rev'))
    scores = torch.nan_to_num(torch.stack(rows, dim=0), neginf=-1e9)
    return pointer_marginal_loss(
        scores[None], vocab_size,
        torch.tensor([vocab_targets], device=model.device),
        torch.tensor([copy_flags], device=model.device),
        matrix[None], label_smoothing=0.0)


def semantic_key(row):
    return (row['intent'], row['relation'], row['structure'], row['polarity'],
            row['owner'], row['item'], row['quantity'])


@torch.no_grad()
def realize_semantic(model, row, max_len=32):
    model.eval()
    source = model.semantic_tokens(row)
    if source is None:
        return []
    context = model.factor_context(row) if hasattr(model, 'factor_context') else None
    words, memory, pad = encode_source(model, source, context)
    prefix = [model.ids['@start']]
    output = []
    for _ in range(max_len):
        batch = torch.tensor([prefix], device=model.device)
        scores = masked(model, model.net.decode(memory, pad, batch)[0, -1], words, '@rev')
        index = int(scores.argmax())
        if index == model.ids['@end']:
            break
        prefix.append(index)
        word = (model.vocab[index] if index < len(model.vocab)
                else words[index - len(model.vocab)])
        if not word.startswith('@'):
            output.append(word)
    return output


def evaluate(model, rows, study_combos):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0, polarity=0,
                  arguments=0, parse_exact=0, realize_semantic=0,
                  novel_total=0, novel_parse_exact=0, novel_realize_semantic=0,
                  seen_total=0, seen_parse_exact=0, seen_realize_semantic=0)
    factor_keys = ('intent', 'relation', 'structure', 'polarity')
    confusions = {key: {} for key in factor_keys}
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
        exact = semantic_key(predicted) == semantic_key(gold)
        counts['parse_exact'] += int(exact)
        realized = realize_semantic(model, gold)
        reparsed = model.parse_factors(' '.join(realized)) if realized else None
        realize_ok = bool(reparsed) and semantic_key(reparsed) == semantic_key(gold)
        counts['realize_semantic'] += int(realize_ok)
        if novel:
            counts['novel_total'] += 1
            counts['novel_parse_exact'] += int(exact)
            counts['novel_realize_semantic'] += int(realize_ok)
        else:
            counts['seen_total'] += 1
            counts['seen_parse_exact'] += int(exact)
            counts['seen_realize_semantic'] += int(realize_ok)
        if not exact and len(errors) < 24:
            keys = (*factor_keys, *ROLES)
            errors.append(dict(
                text=row['text'],
                gold={key: gold.get(key) for key in keys},
                predicted={key: predicted.get(key) for key in keys}))
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'realize_semantic'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['novel_realize_semantic_rate'] = counts['novel_realize_semantic'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    counts['seen_realize_semantic_rate'] = counts['seen_realize_semantic'] / max(1, counts['seen_total'])
    counts['confusions'] = confusions
    counts['errors_examples'] = errors
    return counts
