"""NEXUS-106 utterance-level stochastic worker and verifiable reward utilities."""

import math
import re

import torch

from language093 import CAP, flatten, masked

TEMPERATURE = 0.8


def _text(words):
    if not words:
        return ''
    text = re.sub(r'\s+([.,!?])', r'\1', ' '.join(words))
    return text[:1].upper() + text[1:]


def _clean(text):
    return re.sub(r'\s+', ' ', text).strip()


@torch.no_grad()
def sample_sequence(model, frames, temperature=TEMPERATURE):
    flat = flatten(frames)
    if not flat or len(flat) >= CAP:
        return [], ''
    words, memory, pad = model.encode(flat, '@rev', model.plan_context(flat))
    chosen = [model.ids['@start']]
    ids, output = [], []
    limit = min(CAP - 1, max(16, 2 * len(flat) + 8))
    for _ in range(limit):
        batch = torch.tensor([chosen], device=model.device)
        scores = masked(model, model.net.decode(memory, pad, batch)[0, -1], words, '@rev')
        probs = (scores / max(0.05, float(temperature))).softmax(-1)
        if not torch.isfinite(probs).all():
            probs = torch.nan_to_num(probs, nan=0.0, posinf=0.0, neginf=0.0)
        if float(probs.sum()) <= 0.0:
            break
        index = int(torch.multinomial(probs, 1).item())
        if index == model.ids['@end']:
            ids.append(index)
            break
        chosen.append(index)
        ids.append(index)
        word = (model.vocab[index] if index < len(model.vocab)
                else words[index - len(model.vocab)])
        output.append(word)
    return ids, _clean(_text(output))


def sequence_logprob(model, source_flat, token_ids):
    if not source_flat or not token_ids or len(source_flat) >= CAP:
        return None
    words, memory, pad = model.encode(source_flat, '@rev', model.plan_context(source_flat))
    prefix = [model.ids['@start'], *token_ids[:-1]]
    batch = torch.tensor([prefix], device=model.device)
    raw = model.net.decode(memory, pad, batch)[0]
    rows = []
    for index in range(len(token_ids)):
        rows.append(masked(model, raw[index], words, '@rev'))
    logits = torch.stack(rows, dim=0)
    logp = torch.nan_to_num(logits.log_softmax(-1), neginf=-1e9)
    targets = torch.tensor(token_ids, device=model.device)
    return logp.gather(1, targets[:, None]).squeeze(1).sum()


def verifiable_reward(base_parser, frames, text):
    wanted = [list(frame) for frame in frames]
    if not text:
        return 0.0
    predicted = base_parser.hypotheses(text, speaker='tril')['frames']
    if not predicted:
        return 0.0
    matches = sum(1 for left, right in zip(predicted, wanted) if left == right)
    coverage = matches / max(1, len(wanted))
    exact = float(predicted == wanted)
    return 0.5 * coverage + 0.5 * exact
