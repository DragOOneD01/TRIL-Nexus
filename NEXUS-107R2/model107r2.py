"""NEXUS-107R2 fix for reverse_loss copy pointer indexing."""

import torch

import model107 as _m
from language093 import masked
from nexus028r9_model import pointer_marginal_loss


def reverse_loss(model, row):
    source = _m.semantic_tokens(row)
    target = _m.tokenize(row['text'])
    words, memory, pad = _m.encode_tokens(model, source)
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
