"""NEXUS-095 translator arms A, B and C.

A: repaired 081/R9 pointer translator with separate forward and reverse
   transducers, warm-started from the protected NEXUS-093 parent.
B: compact larger seq2seq transducer trained from scratch.
C: learned modular parser (template classifier + slot pointer) for forward,
   with a compact seq2seq transducer trained from scratch for reverse.

No phrase-to-answer table or hardcoded realization is used.  The only schema
constraint is that literal arguments are copied from the source surface; the
parser templates are derived from the training targets at training time.
"""

import math

import torch
from torch import nn
from torch.nn import functional as F

from learner091r2 import parse as old_inventory, stream as old_stream
from language093 import (CAP, EXTRA, CONTROL, VOCAB_ROWS, flatten, lane, literal,
                         masked, read_frames, tokens)
from language094 import Translator094
from nexus028r9_model import TransducerR9, pointer_marginal_loss
from nexus028r8_model import encode_ngrams, token_shape


def build_vocabulary(parent, rows):
    additions = set(EXTRA)
    for row in rows:
        additions.update(tokens(row['text']))
    return [*parent.vocab, *sorted(additions - set(parent.vocab))]


def _encode_batch_net(model, sources, directions, contexts, net):
    rows = [[label, *source] for label, source in zip(directions, sources, strict=True)]
    width = max(map(len, rows))
    if width > CAP:
        raise ValueError('Source exceeds the original 081 token capacity')
    ids = torch.tensor([[model.ids.get(w, 1) for w in row] + [0] * (width - len(row))
                        for row in rows], device=model.device)
    shapes = torch.tensor([[token_shape(w) for w in row] + [0] * (width - len(row))
                           for row in rows], device=model.device)
    grams, offsets = encode_ngrams(rows, width, model.device)
    memory, pad = net.encode(ids, shapes, grams, offsets, torch.stack(contexts))
    return rows, memory, pad


def supervised_batch_net(model, examples, net):
    """Per-example pointer-marginal NLL using an explicit transducer."""
    if not examples:
        raise ValueError('empty supervision batch')
    sources = [list(item['source']) for item in examples]
    directions = [item['direction'] for item in examples]
    contexts = [item['context'] for item in examples]
    rows, memory, pad = _encode_batch_net(model, sources, directions, contexts, net)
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
    logits = net.decode(memory, pad, prefix)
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


def sequence_nll_net(model, source, target, direction, context, net):
    """Teacher-forced average NLL using an explicit transducer."""
    words, memory, pad = model.encode(source, direction, context)
    vocab_targets, copy_flags, matches = [], [], []
    target_words = [*target, '@end']
    prefix = [model.ids['@start']]
    for word in target_words:
        hits = [i > 0 and value == word and not value.startswith('@')
                for i, value in enumerate(words)]
        if word.startswith('@'):
            use_copy = False
            vocab_target = model.ids.get(word, 1)
        else:
            use_copy = bool(any(hits)) if direction == '@rev' else True
            vocab_target = model.ids.get(word, 1)
        copy_flags.append(use_copy)
        vocab_targets.append(vocab_target)
        matches.append(hits)
        prefix.append(len(model.vocab) + hits.index(True) if use_copy else vocab_target)
    ids = torch.tensor([prefix[:-1]], device=model.device)
    raw_scores = net.decode(memory, pad, ids)
    scores = masked(model, raw_scores, words, direction)
    if direction == '@rev':
        oov = [j for j, (word, hits) in enumerate(zip(target_words, matches))
               if not word.startswith('@') and not any(hits) and word not in model.ids]
        if oov:
            scores[0, oov, 1] = raw_scores[0, oov, 1]
    scores = torch.nan_to_num(scores, neginf=-1e9)
    return pointer_marginal_loss(
        scores, len(model.vocab),
        torch.tensor([vocab_targets], device=model.device),
        torch.tensor([copy_flags], device=model.device),
        torch.tensor([matches], device=model.device),
        label_smoothing=0.0)


class TranslatorA(Translator094):
    """Repaired 081/R9 pointer translator with independent fwd/rev transducers."""

    def __init__(self, vocabulary, academy):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        kwargs = dict(dim=64, nhead=4, num_layers=1, ff_dim=128,
                      academy_dim=width, dropout=.10)
        self.fwd_net = TransducerR9(len(vocabulary), **kwargs)
        self.rev_net = TransducerR9(len(vocabulary), **kwargs)
        self.net = self.fwd_net
        self.revision = nn.Linear(6, 64, bias=False)

    @classmethod
    def from_parent(cls, parent, vocabulary, device):
        model = cls(vocabulary, parent.academy).to(device)
        old_state = parent.net.state_dict()
        for net in (model.fwd_net, model.rev_net):
            state = net.state_dict()
            for name, value in old_state.items():
                if name in ('word.weight', 'out.weight', 'out.bias'):
                    state[name][:len(parent.vocab)].copy_(value)
                else:
                    if state[name].shape != value.shape:
                        raise ValueError(f'Parent tensor shape mismatch: {name}')
                    state[name].copy_(value)
            net.load_state_dict(state, strict=True)
        model.revision.load_state_dict(parent.revision.state_dict())
        return model

    def _net(self, direction):
        return self.fwd_net if direction == '@fwd' else self.rev_net

    def encode(self, source, direction, context, feedback=None):
        tokens_, args = self.inputs(source, direction, context)
        memory, pad = self._net(direction).encode(*args)
        if feedback is not None:
            signal = self.revision(memory.new_tensor(feedback))
            memory = memory + signal[None, None, :]
        return tokens_, memory, pad

    @torch.no_grad()
    def decode_line(self, source, direction, context):
        if not source or len(source) >= CAP:
            return []
        words, mem, pad = self.encode(source, direction, context)
        net = self._net(direction)
        prefix = [self.ids['@start']]
        output = []
        for _ in range(min(CAP - 1, max(16, 2 * len(source) + 8))):
            batch = torch.tensor([prefix], device=self.device)
            scores = masked(self, net.decode(mem, pad, batch)[0, -1], words, direction)
            index = int(scores.argmax())
            if index == self.ids['@end']:
                return output
            prefix.append(index)
            output.append(self.vocab[index] if index < len(self.vocab)
                          else words[index - len(self.vocab)])
        return []

    @torch.no_grad()
    def frame_nll(self, text, frames, speaker='user'):
        if not frames:
            return float('inf')
        raw = ('TRIL: ' + text) if speaker == 'tril' else text
        source = tokens(raw)
        target = flatten(frames)
        if not source or len(source) >= CAP or not target or len(target) >= CAP:
            return float('inf')
        if read_frames(target) != [list(frame) for frame in frames]:
            return float('inf')
        if any(literal(word) and word not in source for word in target):
            return float('inf')
        was_training = self.training
        self.eval()
        try:
            value = sequence_nll_net(self, source, target, '@fwd',
                                     self.context(raw), self.fwd_net)
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def reverse_nll(self, frames, text, speaker='user'):
        if not frames:
            return float('inf')
        target = tokens(text)
        source = flatten(frames)
        if not target or len(target) >= CAP or len(source) >= CAP:
            return float('inf')
        if read_frames(source) != [list(frame) for frame in frames]:
            return float('inf')
        was_training = self.training
        self.eval()
        try:
            value = sequence_nll_net(self, source, target, '@rev',
                                     self.context(None), self.rev_net)
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def beam_hypotheses(self, text, speaker='user', width=4):
        source_text = 'TRIL: ' + text if speaker == 'tril' else text
        source = tokens(source_text)
        if not source or len(source) >= CAP:
            return []
        was_training = self.training
        self.eval()
        try:
            words, memory, pad = self.encode(source, '@fwd', self.context(source_text))
            net = self.fwd_net
            start, end = self.ids['@start'], self.ids['@end']
            beams = [([start], [], 0.0, False)]
            finished = []
            limit = min(CAP - 1, max(16, 2 * len(source) + 8))
            for _ in range(limit):
                active = [beam for beam in beams if not beam[3]]
                if not active:
                    break
                expanded = []
                for prefix, output, score, _ in active:
                    batch = torch.tensor([prefix], device=self.device)
                    scores = masked(self, net.decode(memory, pad, batch)[0, -1],
                                    words, '@fwd')
                    logp = scores.log_softmax(-1)
                    k = min(width * 2, logp.numel())
                    values, indices = torch.topk(logp, k)
                    for value, index in zip(values.tolist(), indices.tolist()):
                        if value == float('-inf'):
                            continue
                        if index == end:
                            finished.append((prefix + [index], output, score + value, True))
                        else:
                            word = (self.vocab[index] if index < len(self.vocab)
                                    else words[index - len(self.vocab)])
                            expanded.append((prefix + [index], [*output, word],
                                             score + value, False))
                if not expanded:
                    break
                expanded.sort(key=lambda item: item[2] / (len(item[1]) + 1), reverse=True)
                beams = expanded[:width]
                if len(finished) >= width * 2:
                    break
            if not finished:
                return []
            unique = {}
            for _, output, score, _ in finished:
                key = tuple(output)
                average = score / (len(output) + 1)
                if key not in unique or average > unique[key]['score']:
                    frames = read_frames(output)
                    unique[key] = dict(stream=output, frames=frames,
                                       inventory=old_inventory(output),
                                       score=average, logprob=score,
                                       length=len(output),
                                       structure_valid=bool(frames))
            ranked = sorted(unique.values(), key=lambda item: item['score'], reverse=True)
            return ranked[:width]
        finally:
            self.train(was_training)


class TranslatorB(Translator094):
    """Compact larger seq2seq transducer trained from scratch."""

    def __init__(self, vocabulary, academy):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)


class TranslatorC(Translator094):
    """Learned modular parser for forward, seq2seq reverse for realization."""

    def __init__(self, vocabulary, academy, templates):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)
        self.templates = [list(t) for t in templates]
        self.template_ids = {tuple(t): i for i, t in enumerate(self.templates)}
        self.max_slots = max((sum(1 for x in t if x == '@slot') for t in self.templates),
                             default=1)
        dim = self.net.dim
        self.template_head = nn.Linear(dim, len(self.templates))
        self.slot_queries = nn.Parameter(torch.randn(self.max_slots, dim) * 0.02)

    def parser_logits(self, source, direction, context):
        words, memory, pad = self.encode(source, direction, context)
        mask = ~pad[0]
        pooled = memory[0][mask].mean(0)
        template_logits = self.template_head(pooled)
        ptr_logits = (self.slot_queries @ memory[0].T) * (self.net.dim ** -0.5)
        legal = torch.tensor(
            [i > 0 and not w.startswith('@') and any(ch.isalnum() for ch in w)
             for i, w in enumerate(words)],
            dtype=torch.bool, device=self.device)
        ptr_logits = ptr_logits.masked_fill(~legal[None, :], -1e9)
        return words, template_logits, ptr_logits

    def hypotheses(self, text, speaker='user'):
        if speaker == 'tril':
            text = 'TRIL: ' + text
        source = tokens(text)
        if not source or len(source) >= CAP:
            return dict(stream=[], frames=[], inventory=[], structure_valid=False)
        words, template_logits, ptr_logits = self.parser_logits(
            source, '@fwd', self.context(text))
        tid = int(template_logits.argmax())
        template = self.templates[tid]
        output, slot = [], 0
        for token in template:
            if token == '@slot':
                position = int(ptr_logits[slot].argmax())
                output.append(words[position] if 0 <= position < len(words) else '@unk')
                slot += 1
            else:
                output.append(token)
        frames = read_frames(output)
        return dict(stream=output, frames=frames, inventory=old_inventory(output),
                    structure_valid=bool(frames) and read_frames(output) == frames)

    @torch.no_grad()
    def frame_nll(self, text, frames, speaker='user'):
        if not frames:
            return float('inf')
        raw = ('TRIL: ' + text) if speaker == 'tril' else text
        source = tokens(raw)
        target = flatten(frames)
        if not source or len(source) >= CAP or not target or len(target) >= CAP:
            return float('inf')
        if read_frames(target) != [list(frame) for frame in frames]:
            return float('inf')
        if any(literal(word) and word not in source for word in target):
            return float('inf')
        template = tuple('@slot' if literal(word) else word for word in target)
        tid = self.template_ids.get(template)
        if tid is None:
            return float('inf')
        was_training = self.training
        self.eval()
        try:
            words, template_logits, ptr_logits = self.parser_logits(
                source, '@fwd', self.context(raw))
            total = F.log_softmax(template_logits, dim=-1)[tid]
            slot = 0
            for index, token in enumerate(template):
                if token != '@slot':
                    continue
                value = target[index]
                positions = [j for j, word in enumerate(words)
                             if j > 0 and word == value and not word.startswith('@')
                             and any(ch.isalnum() for ch in word)]
                if not positions:
                    return float('inf')
                logp = F.log_softmax(ptr_logits[slot], dim=-1)
                total = total + torch.logsumexp(logp[positions], dim=0)
                slot += 1
            number = float((-total / (1 + slot)).detach())
            return number if math.isfinite(number) else float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def beam_hypotheses(self, text, speaker='user', width=4):
        return []


def parser_batch_loss(model, examples):
    """Mean parser loss over examples with source, target and context."""
    if not examples:
        return model.net.word.weight.new_zeros(())
    losses = []
    for item in examples:
        words, template_logits, ptr_logits = model.parser_logits(
            item['source'], '@fwd', item['context'])
        target = item['target']
        template = tuple('@slot' if literal(word) else word for word in target)
        tid = model.template_ids.get(template)
        if tid is None:
            raise ValueError(f'Parser template absent from training vocabulary: {template}')
        parts = [F.cross_entropy(template_logits[None],
                                 torch.tensor([tid], device=model.device))]
        slot = 0
        for index, token in enumerate(template):
            if token != '@slot':
                continue
            value = target[index]
            positions = [j for j, word in enumerate(words)
                         if j > 0 and word == value and not word.startswith('@')
                         and any(ch.isalnum() for ch in word)]
            if not positions:
                raise ValueError(f'Parser slot value absent from source: {value!r}')
            logp = F.log_softmax(ptr_logits[slot], dim=-1)
            parts.append(-torch.logsumexp(logp[positions], dim=0))
            slot += 1
        losses.append(torch.stack(parts).mean())
    return torch.stack(losses).mean()
