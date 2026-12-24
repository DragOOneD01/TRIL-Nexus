"""NEXUS-107 factorized semantic translator (intent / relation / structure + copy)."""

import math
import re

import torch
from torch import nn
from torch.nn import functional as F

from language093 import CAP, masked
from nexus028r8_model import encode_ngrams, token_shape
from nexus028r9_model import TransducerR9, pointer_marginal_loss
from corpus107 import INTENTS, RELATIONS, STRUCTURES


TOKEN_RE = re.compile(r"[a-z0-9]+(?:['’-][a-z0-9]+)?")
CONTROLS = (
    '@pad', '@unk', '@start', '@end', '@none',
    '@intent', '@relation', '@structure', '@owner', '@item', '@quantity',
    *INTENTS, *RELATIONS, *STRUCTURES,
)
ROLES = ('owner', 'item', 'quantity')


def tokenize(text):
    return TOKEN_RE.findall(str(text).casefold())


def build_vocabulary(rows):
    words = set()
    for row in rows:
        words.update(tokenize(row['text']))
    return [*CONTROLS, *sorted(words - set(CONTROLS))]


def encode_tokens(model, raw_tokens):
    if not raw_tokens:
        raw_tokens = ['@none']
    ids = torch.tensor([[model.ids.get(word, 1) for word in raw_tokens]],
                       device=model.device)
    shapes = torch.tensor([[token_shape(word) for word in raw_tokens]],
                          device=model.device)
    grams, offsets = encode_ngrams([raw_tokens], len(raw_tokens), model.device)
    context = torch.zeros((1, model.net.academy_dim), device=model.device)
    memory, pad = model.net.encode(ids, shapes, grams, offsets, context)
    return raw_tokens, memory, pad


class Factor107(nn.Module):
    def __init__(self, vocabulary, academy):
        super().__init__()
        self.vocab = vocabulary
        self.ids = {word: index for index, word in enumerate(vocabulary)}
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        dim = self.net.dim
        self.intent_head = nn.Linear(dim, len(INTENTS))
        self.relation_head = nn.Linear(dim, len(RELATIONS))
        self.structure_head = nn.Linear(dim, len(STRUCTURES))
        self.role_queries = nn.Parameter(torch.randn(len(ROLES), dim) * 0.02)
        self.none_logits = nn.Parameter(torch.zeros(len(ROLES)))

    @property
    def device(self):
        return self.net.word.weight.device

    def factor_logits(self, text):
        raw = tokenize(text)
        words, memory, pad = encode_tokens(self, raw)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        intents = self.intent_head(pooled)
        relations = self.relation_head(pooled)
        structures = self.structure_head(pooled)
        ptr = (self.role_queries @ memory[0].T) * (self.net.dim ** -0.5)
        legal = torch.tensor(
            [not word.startswith('@') and any(ch.isalnum() for ch in word)
             for word in words], dtype=torch.bool, device=self.device)
        ptr = ptr.masked_fill(~legal[None, :], -1e9)
        ptr = torch.cat([ptr, self.none_logits[:, None]], dim=1)
        return words, intents, relations, structures, ptr


def forward_loss(model, row):
    words, intents, relations, structures, ptr = model.factor_logits(row['text'])
    losses = []
    losses.append(F.cross_entropy(intents[None],
                                  torch.tensor([INTENTS.index(row['intent'])],
                                               device=model.device)))
    losses.append(F.cross_entropy(relations[None],
                                  torch.tensor([RELATIONS.index(row['relation'])],
                                               device=model.device)))
    losses.append(F.cross_entropy(structures[None],
                                  torch.tensor([STRUCTURES.index(row['structure'])],
                                               device=model.device)))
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
    return torch.stack(losses).mean()


def semantic_tokens(row):
    return ['@intent', row['intent'], '@relation', row['relation'],
            '@structure', row['structure'], '@owner', row['owner'],
            '@item', row['item'], '@quantity', row['quantity']]


def reverse_loss(model, row):
    source = semantic_tokens(row)
    target = tokenize(row['text'])
    words, memory, pad = encode_tokens(model, source)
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
        prefix.append(vocab_size + hits.index(True) if use_copy else model.ids.get(word, 1))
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


def parse_factors(model, text):
    model.eval()
    with torch.no_grad():
        words, intents, relations, structures, ptr = model.factor_logits(text)
        output = dict(text=text,
                      intent=INTENTS[int(intents.argmax())],
                      relation=RELATIONS[int(int(relations.argmax()))],
                      structure=STRUCTURES[int(int(structures.argmax()))])
        for role_index, role in enumerate(ROLES):
            position = int(ptr[role_index].argmax())
            output[role] = '@none' if position == len(words) else words[position]
        return output


@torch.no_grad()
def realize_semantic(model, row, max_len=32):
    model.eval()
    source = semantic_tokens(row)
    words, memory, pad = encode_tokens(model, source)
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


def semantic_key(row):
    return (row['intent'], row['relation'], row['structure'],
            row['owner'], row['item'], row['quantity'])


def evaluate(model, rows):
    model.eval()
    counts = dict(total=len(rows), intent=0, relation=0, structure=0,
                  arguments=0, parse_exact=0, realize_semantic=0)
    for row in rows:
        predicted = parse_factors(model, row['text'])
        gold = dict(row)
        counts['intent'] += int(predicted['intent'] == gold['intent'])
        counts['relation'] += int(predicted['relation'] == gold['relation'])
        counts['structure'] += int(predicted['structure'] == gold['structure'])
        args_ok = all(predicted[role] == gold[role] for role in ROLES)
        counts['arguments'] += int(args_ok)
        counts['parse_exact'] += int(semantic_key(predicted) == semantic_key(gold))
        realized = realize_semantic(model, gold)
        reparsed = parse_factors(model, ' '.join(realized)) if realized else None
        counts['realize_semantic'] += int(bool(reparsed) and
                                          semantic_key(reparsed) == semantic_key(gold))
    for key in ('intent', 'relation', 'structure', 'arguments', 'parse_exact',
                'realize_semantic'):
        counts[key + '_rate'] = counts[key] / max(1, counts['total'])
    return counts
