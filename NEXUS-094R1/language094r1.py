"""NEXUS-094R1 batched pointer supervision and vocabulary expansion.

Reuses the NEXUS-094 translator, sequence realization and calibration code
without modifying it.  Adds only a batched teacher-forced objective so that
balanced multi-example updates can be computed efficiently.
"""

import torch

from language093 import masked
from language094 import expanded as _expanded
from model091r4 import encode_batch
from nexus028r9_model import pointer_marginal_loss


def expanded(parent, rows, reserved_copy=()):
    """Add every study token; never exclude a literal needed for reverse training."""
    return _expanded(parent, rows, ())


def supervised_batch(model, examples):
    """Return one pointer-marginal NLL per source/target example.

    Each example is a dict with ``source`` (token list), ``target`` (token list),
    ``direction`` ('@fwd' or '@rev') and ``context`` (encoder context tensor).
    The decoder runs as one padded batch; the loss is then averaged per example
    so long claim sequences cannot dominate short social examples.
    """
    if not examples:
        raise ValueError('empty supervision batch')
    sources = [list(item['source']) for item in examples]
    directions = [item['direction'] for item in examples]
    contexts = [item['context'] for item in examples]
    rows, memory, pad = encode_batch(model, sources, directions, contexts)
    width = memory.shape[1]
    vocab_size = len(model.vocab)
    batch = len(examples)
    max_length = max(len(item['target']) + 1 for item in examples)
    prefix = torch.zeros((batch, max_length), dtype=torch.long, device=model.device)
    vocab_targets = torch.zeros((batch, max_length), dtype=torch.long, device=model.device)
    copy_flags = torch.zeros((batch, max_length), dtype=torch.bool, device=model.device)
    matches = torch.zeros((batch, max_length, width), dtype=torch.bool, device=model.device)
    for index, item in enumerate(examples):
        target_words = [*item['target'], '@end']
        row = rows[index]
        prefix_ids = [model.ids['@start']]
        for position, word in enumerate(target_words):
            hits = [i > 0 and value == word and not value.startswith('@')
                    for i, value in enumerate(row)]
            use_copy = (not word.startswith('@')
                        and (item['direction'] == '@fwd' or any(hits) or word not in model.ids))
            if use_copy and not any(hits):
                raise ValueError(f'Unsupported copy token {word!r} in {item["direction"]}')
            if not use_copy and word not in model.ids:
                raise ValueError(f'Unsupported supervised token {word!r} in {item["direction"]}')
            vocab_targets[index, position] = model.ids.get(word, 1)
            copy_flags[index, position] = use_copy
            if hits:
                matches[index, position, :len(hits)] = torch.tensor(
                    hits, dtype=torch.bool, device=model.device)
            next_id = (vocab_size + hits.index(True)) if use_copy else model.ids[word]
            prefix_ids.append(next_id)
        prefix[index, :len(target_words)] = torch.tensor(
            prefix_ids[:-1], dtype=torch.long, device=model.device)
    logits = model.net.decode(memory, pad, prefix)
    scores = logits.clone()
    for index, item in enumerate(examples):
        row = rows[index]
        padded_row = [*row, *(['@pad'] * (width - len(row)))]
        scores[index] = masked(model, logits[index], padded_row, item['direction'])
    scores = torch.nan_to_num(scores, neginf=-1e9)
    losses = [
        pointer_marginal_loss(scores[index:index + 1], vocab_size,
                              vocab_targets[index:index + 1],
                              copy_flags[index:index + 1],
                              matches[index:index + 1], label_smoothing=0.)
        for index in range(batch)
    ]
    return torch.stack(losses)
