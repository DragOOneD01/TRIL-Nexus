"""Bidirectional learned translation using the historical R9 pointer decoder."""
import hashlib
import json

import torch
from torch import nn
from torch.nn import functional as F

from bridge081 import CAP, CONTROL, FIELDS, execute, parse, stream, witness_signal, words
from nexus028r9_model import TransducerR9, pointer_marginal_loss
from nexus028r8_model import encode_ngrams, token_shape

SPECIAL = ('@pad', '@unk', '@start', '@end', '@fwd', '@rev', '@reconstruct')


class Translator(nn.Module):
    def __init__(self, vocabulary, academy):
        super().__init__()
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        # The owner controls the only trainable module. Academy lives outside it.
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=64, nhead=4, num_layers=1,
                               ff_dim=128, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)

    @property
    def device(self):
        return self.net.word.weight.device

    def context(self, raw):
        width = self.net.academy_dim
        if not raw:
            return torch.zeros(width, device=self.device)
        try:
            _, hidden, pad = self.academy.encode([raw])
            return hidden[0, ~pad[0]].mean(dim=0)
        except ValueError:
            return torch.zeros(width, device=self.device)

    def inputs(self, source, direction, context):
        tokens = [direction, *source]
        if len(tokens) > CAP:
            raise ValueError('input exceeds experimental token budget')
        ids = torch.tensor([[self.ids.get(w, 1) for w in tokens]], device=self.device)
        shapes = torch.tensor([[token_shape(w) for w in tokens]], device=self.device)
        grams, offsets = encode_ngrams([tokens], len(tokens), self.device)
        return tokens, (ids, shapes, grams, offsets, context[None])

    def encode(self, source, direction, context, feedback=None):
        tokens, args = self.inputs(source, direction, context)
        memory, pad = self.net.encode(*args)
        if feedback is not None:
            signal = self.revision(memory.new_tensor(feedback))
            memory = memory + signal[None, None, :]
        return tokens, memory, pad

    def loss(self, source, target, direction, context, feedback=None):
        tokens, mem, pad = self.encode(source, direction, context, feedback)
        vocab_size = len(self.vocab)
        sequence = [self.ids['@start']]
        vocab_targets, copies, occurrences = [], [], []
        for word in (*target, '@end'):
            matches = [i > 0 and word == x and not word.startswith('@') for i, x in enumerate(tokens)]
            copy = any(matches) and word not in self.ids
            if not copy and word not in self.ids:
                raise ValueError(f'uncopyable curriculum token {word!r}')
            vocab_targets.append(self.ids.get(word, 1))
            copies.append(copy)
            occurrences.append(matches)
            sequence.append(vocab_size + matches.index(True) if copy else self.ids[word])
        y = torch.tensor([sequence[:-1]], device=self.device)
        scores = self.net.decode(mem, pad, y)
        return pointer_marginal_loss(scores, vocab_size, torch.tensor([vocab_targets], device=self.device),
                                    torch.tensor([copies], device=self.device),
                                    torch.tensor([occurrences], device=self.device), label_smoothing=0.)

    def representation(self, source, direction, context):
        _, hidden, pad = self.encode(source, direction, context)
        return hidden[0, ~pad[0]].mean(0)

    @torch.no_grad()
    def generate(self, source, direction, context, feedback=None):
        tokens, mem, pad = self.encode(source, direction, context, feedback)
        legal_copy = mem.new_tensor([i > 0 and not x.startswith('@') for i, x in enumerate(tokens)]).bool()
        sequence = [self.ids['@start']]
        result = []
        pointers = []
        margins = []
        probabilities = []
        allowed = set(FIELDS) | {'@yes', '@no', '@end'}
        invalid = [i for i, word in enumerate(self.vocab)
                   if (direction == '@fwd' and word not in allowed) or
                   (direction != '@fwd' and word.startswith('@') and word != '@end')]
        for _ in range(min(CAP - 1, max(12, len(source) * 2 + 5))):
            scores = self.net.decode(mem, pad, torch.tensor([sequence], device=self.device))[0, -1]
            scores[invalid] = -torch.inf
            scores[len(self.vocab):].masked_fill_(~legal_copy, -torch.inf)
            top = scores.topk(2).values
            index = int(scores.argmax())
            sequence.append(index)
            margins.append(float((top[0] - top[1]).clamp(max=100)))
            probabilities.append(float(scores.softmax(-1)[index]))
            if index == self.ids['@end']:
                break
            if index < len(self.vocab):
                result.append(self.vocab[index])
                pointers.append(None)
            else:
                position = index - len(self.vocab)
                result.append(tokens[position])
                pointers.append(position - 1)
        return dict(tokens=result, pointers=pointers, terminated=sequence[-1] == self.ids['@end'],
                    minimum_margin=min(margins), minimum_probability=min(probabilities),
                    encoder_state=hashlib.sha256(mem.detach().cpu().contiguous().numpy().tobytes()).hexdigest())

    def forward_proposal(self, text, feedback=None):
        source = words(text)
        if not source or len(source) >= CAP:
            return dict(frames=[], reason='empty or outside token budget')
        output = self.generate(source, '@fwd', self.context(text), feedback)
        try:
            if output['terminated']:
                output['frames'] = parse(output['tokens'])
                start = 0
                provenance = []
                for occurrence, frame in enumerate(output['frames']):
                    stop = start + len(stream([frame]))
                    positions = output['pointers'][start:stop]
                    provenance.append(dict(occurrence=occurrence, source='utterance',
                                           token_positions=positions))
                    start = stop
                output['provenance'] = provenance
            else:
                raise ValueError('decoder did not terminate')
        except ValueError as exc:
            output.update(frames=[], reason=str(exc))
        return output

    def reverse(self, frames):
        if not frames:
            return dict(text=None, terminated=False, tokens=[])
        source = stream(frames)
        if len(source) >= CAP:
            return dict(text=None, terminated=False, tokens=[])
        output = self.generate(source, '@rev', self.context(None))
        if output['terminated'] and output['tokens']:
            text = ' '.join(output['tokens'])
            for punctuation in ('.', ',', '?', '!'):
                text = text.replace(' '+punctuation, punctuation)
            output['text'] = text
        else:
            output['text'] = None
        return output


def vocabulary(rows):
    # Generate only fixed English function words. Open identities, quantities and
    # relation payload values are routed through pointers in both directions.
    literals = {w for row in rows for frame in row['graph'] + row['negative']
                for w in stream([frame]) if not w.startswith('@')}
    known = {w for row in rows for key in ('text', 'paraphrase', 'distractor') for w in words(row[key])}
    return list(SPECIAL) + sorted((known - literals) | set(FIELDS) | (CONTROL - set(SPECIAL)))


@torch.no_grad()
def infer(model, cognitive, text, *, public=(), recurrence='single', alternate=(), evidence_query=(),
          initial_proposal=None):
    initial = model.forward_proposal(text) if initial_proposal is None else initial_proposal
    revised = initial
    observed = alternate if recurrence == 'shuffled' else public if recurrence in ('verified', 'recurrent') else ()
    signal = [0.] * 6
    trace = {}
    if recurrence != 'single' and initial.get('tokens'):
        signal, trace = witness_signal(cognitive, initial['frames'], observed, verified=recurrence != 'recurrent')
        if any(signal):
            revised = model.forward_proposal(text, signal)
    native = execute(cognitive, revised['frames'], public)
    # Independent typed intent is deliberately outside the inferred frame list.
    independent = execute(cognitive, evidence_query, public) if evidence_query else None
    status = 'UNRESOLVED'
    if revised['frames'] and revised['frames'] != [('@unknown',)] and not native['diagnostics']:
        status = 'HYPOTHESIS'
    return dict(status=status, initial=initial, revised=revised,
                feedback=signal, feedback_trace=trace, native=native, independent=independent)
