"""Adapt the original 081 pointer translator to native inventory operations."""

import hashlib
import re

import torch

from bridge081 import CAP, words
from lessons091r2 import FIELDS, QUESTIONS, output_frame
from translator081 import SPECIAL, Translator


SLOTS = dict(FIELDS, value=('owner', 'item', 'attribute', 'quantity'))
CONTROL = {'@' + name for name in SLOTS} | {'@none'}
COPY = re.compile(r"[a-z]+(?:['’-][a-z]+)*|[0-9]+")


def tokens(text):
    return words(text.casefold())


def stream(operations):
    return [token for op in operations
            for token in ('@'+op['op'], *(str(op.get(role) or '@none') if op.get(role) != 0 else '0'
                                         for role in SLOTS[op['op']]))]


def parse(values, reverse=False):
    result, offset = [], 0
    while offset < len(values) and len(result) < 6:
        tag = values[offset]
        name = tag[1:] if tag.startswith('@') else ''
        if name not in SLOTS or (name == 'value') != reverse:
            return []
        fields = SLOTS[name]
        payload = values[offset+1:offset+1+len(fields)]
        if len(payload) != len(fields):
            return []
        op = dict(op=name)
        for field, raw in zip(fields, payload, strict=True):
            if raw == '@none' and field == 'attribute':
                continue
            if not COPY.fullmatch(raw) or (field == 'quantity') != raw.isdecimal():
                return []
            if field == 'quantity' and not 0 <= int(raw) <= 255:
                return []
            op[field] = int(raw) if field == 'quantity' else raw
        result.append(op)
        offset += 1 + len(fields)
    if offset != len(values) or sum(op['op'] in QUESTIONS for op in result) > 1:
        return []
    return result


def transferable(row):
    source = tokens(row['text'])
    target = stream(row['operations'])
    return (0 < len(source) < CAP and 0 < len(target) < CAP
            and all(value.startswith('@') or value in source for value in target))


class Learner(Translator):
    @torch.no_grad()
    def decode_line(self, source, direction, context):
        if not source or len(source) >= CAP:
            return []
        sequence, memory, mask = self.encode(source, direction, context)
        allowed = CONTROL | {'@end'}
        illegal = [i for i, word in enumerate(self.vocab)
                   if direction == '@fwd' and word not in allowed
                   or direction == '@rev' and word.startswith('@') and word != '@end']
        copy = torch.tensor([i > 0 and not x.startswith('@') for i, x in enumerate(sequence)],
                            device=self.device, dtype=torch.bool)
        chosen = [self.ids['@start']]
        output = []
        for _ in range(min(CAP-1, 2 * len(source) + 10)):
            scores = self.net.decode(memory, mask, torch.tensor([chosen], device=self.device))[0, -1]
            scores[illegal] = -torch.inf
            scores[len(self.vocab):].masked_fill_(~copy, -torch.inf)
            index = int(scores.argmax())
            if index == self.ids['@end']:
                return output
            output.append(self.vocab[index] if index < len(self.vocab) else sequence[index-len(self.vocab)])
            chosen.append(index)
        return []

    def propose(self, text):
        raw = tokens(text)
        return parse(self.decode_line(raw, '@fwd', self.context(text))) if raw and len(raw) < CAP else []

    def realize(self, operations):
        decoded = self.decode_line(stream(operations), '@rev', self.context(None))
        people = {op[role] for op in operations for role in ('owner', 'recipient') if role in op}
        decoded = [word.capitalize() if word in people else word for word in decoded]
        return re.sub(r'\s+([.,!?])', r'\1', ' '.join(decoded))


def initialize(rows, source, digest, academy, device):
    blob = source.read_bytes()
    if hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError('Historical 081 warm-start checkpoint differs from its manifest')
    import io
    recorded = torch.load(io.BytesIO(blob), map_location='cpu', weights_only=True)
    copy = {item for row in rows for item in stream(row['operations']) if not item.startswith('@')}
    english = {word for row in rows for word in tokens(row['text']) if word not in copy}
    old_vocab = recorded['vocabulary']
    retained = [word for word in old_vocab if word not in copy]
    vocabulary = retained + sorted((CONTROL | english | set(SPECIAL)) - set(retained))
    model = Learner(vocabulary, academy).to(device)
    weights = model.state_dict()
    old_idx = {token: i for i, token in enumerate(old_vocab)}
    for key, tensor in recorded['model'].items():
        if key in ('net.word.weight', 'net.out.weight', 'net.out.bias'):
            for word in retained:
                weights[key][model.ids[word]].copy_(tensor[old_idx[word]])
            for new, old in (('@init', '@stock'), ('@current', '@count')):
                if new in model.ids and old in old_idx:
                    weights[key][model.ids[new]].copy_(tensor[old_idx[old]])
        else:
            if key not in weights or weights[key].shape != tensor.shape:
                raise ValueError(f'Unsupported 081 warm-start tensor: {key}')
            weights[key].copy_(tensor)
    model.load_state_dict(weights, strict=True)
    return model


def loss(model, row, context):
    english = tokens(row['text'])
    formal = stream(row['operations'])
    forward = model.loss(english, formal, '@fwd', context)
    backward = model.loss(formal, english, '@rev', model.context(None))
    if len(row['operations']) == 1 and row['operations'][0]['op'] == 'init':
        op = row['operations'][0]
        output = output_frame(op['owner'], op['item'], op.get('attribute'), row['certificate']['answer'])
        backward = (backward + model.loss(stream([output]), english, '@rev', model.context(None))) / 2
    return (forward + backward) / 2
