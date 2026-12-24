"""NEXUS-109 factorized translator with additive factor embeddings and held-out combination test."""

import re

import torch
from torch import nn
from torch.nn import functional as F

from language093 import masked
from nexus028r8_model import encode_ngrams, token_shape
from nexus028r9_model import TransducerR9, pointer_marginal_loss
from corpus109 import (INTENTS, POLARITIES, RELATIONS, STRUCTURES, combo)


TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")
ROLES = ('owner', 'item', 'quantity')
BASE_CONTROLS = ('@pad', '@unk', '@start', '@end', '@none', '@combo',
                 '@intent', '@relation', '@structure', '@polarity',
                 '@owner', '@item', '@quantity')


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


def encode_tokens(model, raw_tokens, context=None):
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


class Base109(nn.Module):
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

    @property
    def device(self):
        return self.net.word.weight.device

    def pointer_logits(self, text):
        words, memory, pad = encode_tokens(self, tokenize(text))
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words], dtype=torch.bool, device=self.device)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, pooled, ptr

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


class Factor109(Base109):
    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        dim = self.net.dim
        width = self.net.academy_dim
        self.intent_head = nn.Linear(dim, len(INTENTS))
        self.relation_head = nn.Linear(dim, len(RELATIONS))
        self.structure_head = nn.Linear(dim, len(STRUCTURES))
        self.polarity_head = nn.Linear(dim, len(POLARITIES))
        self.intent_embed = nn.Embedding(len(INTENTS), width)
        self.relation_embed = nn.Embedding(len(RELATIONS), width)
        self.structure_embed = nn.Embedding(len(STRUCTURES), width)
        self.polarity_embed = nn.Embedding(len(POLARITIES), width)

    def factor_logits(self, text):
        words, pooled, ptr = self.pointer_logits(text)
        return (words, [self.intent_head(pooled), self.relation_head(pooled),
                        self.structure_head(pooled), self.polarity_head(pooled)], ptr)

    def forward_loss(self, row):
        words, logits, ptr = self.factor_logits(row['text'])
        losses = []
        for head, labels, value in zip(
                logits, (INTENTS, RELATIONS, STRUCTURES, POLARITIES),
                (row['intent'], row['relation'], row['structure'], row['polarity']),
                strict=True):
            losses.append(F.cross_entropy(head[None],
                                          torch.tensor([labels.index(value)],
                                                       device=self.device)))
        losses.extend(self.role_losses(words, ptr, row))
        return torch.stack(losses).mean()

    def factor_context(self, row):
        return (self.intent_embed(torch.tensor([INTENTS.index(row['intent'])], device=self.device))
                + self.relation_embed(torch.tensor([RELATIONS.index(row['relation'])], device=self.device))
                + self.structure_embed(torch.tensor([STRUCTURES.index(row['structure'])], device=self.device))
                + self.polarity_embed(torch.tensor([POLARITIES.index(row['polarity'])], device=self.device)))

    def semantic_tokens(self, row):
        return ['@intent', row['intent'], '@relation', row['relation'],
                '@structure', row['structure'], '@polarity', row['polarity'],
                '@owner', row['owner'], '@item', row['item'],
                '@quantity', row['quantity']]

    def parse_factors(self, text):
        self.eval()
        with torch.no_grad():
            words, logits, ptr = self.factor_logits(text)
            output = dict(text=text)
            for key, head, labels in zip(
                    ('intent', 'relation', 'structure', 'polarity'), logits,
                    (INTENTS, RELATIONS, STRUCTURES, POLARITIES), strict=True):
                output[key] = labels[int(head.argmax())]
            for role_index, role in enumerate(ROLES):
                position = int(ptr[role_index].argmax())
                output[role] = '@none' if position == len(words) else words[position]
            return output


class Flat109(Base109):
    def __init__(self, vocabulary, academy, combos):
        super().__init__(vocabulary, academy)
        self.combos = [tuple(item) for item in combos]
        self.combo_ids = {item: index for index, item in enumerate(self.combos)}
        self.combo_head = nn.Linear(self.net.dim, len(self.combos))

    def factor_logits(self, text):
        words, pooled, ptr = self.pointer_logits(text)
        return words, [self.combo_head(pooled)], ptr

    def forward_loss(self, row):
        words, logits, ptr = self.factor_logits(row['text'])
        losses = [F.cross_entropy(logits[0][None],
                                  torch.tensor([self.combo_ids[combo(row)]],
                                               device=self.device))]
        losses.extend(self.role_losses(words, ptr, row))
        return torch.stack(losses).mean()

    def semantic_tokens(self, row):
        index = self.combo_ids.get(combo(row))
        if index is None:
            return None
        return ['@combo', combo_token(index), '@owner', row['owner'],
                '@item', row['item'], '@quantity', row['quantity']]

    def parse_factors(self, text):
        self.eval()
        with torch.no_grad():
            words, logits, ptr = self.factor_logits(text)
            intent, relation, structure, polarity = self.combos[int(logits[0].argmax())]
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
    words, memory, pad = encode_tokens(model, source, context)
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
    words, memory, pad = encode_tokens(model, source, context)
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
    for row in rows:
        predicted = model.parse_factors(row['text'])
        gold = dict(row)
        novel = combo(gold) not in study_combos
        counts['intent'] += int(predicted['intent'] == gold['intent'])
        counts['relation'] += int(predicted['relation'] == gold['relation'])
        counts['structure'] += int(predicted['structure'] == gold['structure'])
        counts['polarity'] += int(predicted['polarity'] == gold['polarity'])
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
    for key in ('intent', 'relation', 'structure', 'polarity', 'arguments',
                'parse_exact', 'realize_semantic'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    counts['novel_parse_exact_rate'] = counts['novel_parse_exact'] / max(1, counts['novel_total'])
    counts['novel_realize_semantic_rate'] = counts['novel_realize_semantic'] / max(1, counts['novel_total'])
    counts['seen_parse_exact_rate'] = counts['seen_parse_exact'] / max(1, counts['seen_total'])
    counts['seen_realize_semantic_rate'] = counts['seen_realize_semantic'] / max(1, counts['seen_total'])
    return counts
