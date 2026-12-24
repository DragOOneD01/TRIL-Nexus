"""NEXUS-105R1: dialogue-history conditioned plan-context language faculty.

Adds a learned history-context memory on top of the stage-A plan-context
realizer. Model size remains 128x2; no transformer growth.
"""

import math
import re
from pathlib import Path

import torch
from torch import nn

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha
from language093 import CAP, VOCAB_ROWS, flatten, read_frames, tokens
from language094 import Translator094, sequence_nll
from reverse105 import Reverse105, Hybrid105, BASE_100R1_SHA
from train094 import parent


PRIOR_105_SHA = '5e4cbf08a6092fdffe838c5b0be7c29182fa2200992742b233065a8d9d903763'


class Reverse105R1(Reverse105):
    def __init__(self, vocabulary, academy):
        super().__init__(vocabulary, academy)
        width = self.net.academy_dim
        self.history_proj = nn.Linear(self.net.dim, width)
        self.history_norm = nn.LayerNorm(width)

    def history_context(self, history):
        width = self.net.academy_dim
        if not history:
            return torch.zeros(width, device=self.device)
        words = []
        for item in history:
            if isinstance(item, str):
                words.extend(tokens(item))
            else:
                words.extend(item)
        if not words:
            return torch.zeros(width, device=self.device)
        ids = torch.tensor([[self.ids.get(word, 1) for word in words]], device=self.device)
        pooled = self.net.word(ids)[0].mean(0)
        return self.history_norm(self.history_proj(pooled))

    def combine_context(self, flat_source, history=None):
        return self.plan_context(flat_source) + self.history_context(history)

    @torch.no_grad()
    def realize_sequence_history(self, frames, history=None):
        if not frames:
            return ''
        flat = flatten(frames)
        if not flat or len(flat) >= CAP:
            return ''
        decoded = self.decode_line(flat, '@rev', self.combine_context(flat, history))
        if not decoded:
            return ''
        text = re.sub(r'\s+([.,!?])', r'\1', ' '.join(decoded))
        return text[:1].upper() + text[1:]

    def realize_sequence(self, frames):
        return self.realize_sequence_history(frames, None)

    def realize_frames(self, frames):
        return self.realize_sequence(frames)

    @torch.no_grad()
    def reverse_nll(self, frames, text, speaker='user'):
        if not frames:
            return float('inf')
        target = tokens(text)
        source = flatten(frames)
        if not target or len(target) >= CAP or not source or len(source) >= CAP:
            return float('inf')
        if read_frames(source) != [list(frame) for frame in frames]:
            return float('inf')
        was_training = self.training
        self.eval()
        try:
            value = sequence_nll(self, source, target, '@rev',
                                 self.combine_context(source, None))
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)


class Hybrid105R1(Hybrid105):
    def realize_sequence_history(self, frames, history=None):
        return self.reverse_model.realize_sequence_history(frames, history)


def load_base_100r1(core, base_fit_dir):
    from reverse105 import load_base_100r1 as base_loader
    return base_loader(core, base_fit_dir)


def make_reverse(base_parser, core, study, replay, seed, prior_fit=None):
    base_vocab = list(base_parser.vocab)
    additions = set()
    for row in [*study, *replay]:
        additions.update(tokens(row['text']))
    vocabulary = [*base_vocab, *sorted(additions - set(base_vocab))]
    torch.manual_seed(seed)
    model = Reverse105R1(vocabulary, core.engine.academy).to(core.rt.d)
    base_state = base_parser.state_dict()
    state = model.state_dict()
    base_ids = {word: index for index, word in enumerate(base_vocab)}
    if prior_fit is not None:
        fit = Path(prior_fit).resolve()
        result = load(fit / 'training.json')
        picked = result.get('selection') or {}
        if result.get('status') != 'TRAINED_DIAGNOSTIC' or picked.get('sha256') != PRIOR_105_SHA:
            raise ValueError('NEXUS-105 stage-A prior checkpoint differs')
        path = Path(picked['path'])
        if sha(path) != PRIOR_105_SHA:
            raise ValueError('NEXUS-105 stage-A prior file differs')
        record = torch.load(path, map_location='cpu', weights_only=True)
        if record.get('version') != 'NEXUS-105' or record.get('parent') != PARENT_SHA:
            raise ValueError('Unexpected NEXUS-105 prior ancestry')
        prior_vocab = list(record['vocabulary'])
        if prior_vocab[:len(base_vocab)] != base_vocab:
            raise ValueError('NEXUS-105 prior vocabulary does not extend 100R1')
        # Expand or trim vocabulary to the current study set while preserving rows.
        if prior_vocab != vocabulary:
            new_vocab = [*prior_vocab, *sorted(set(vocabulary) - set(prior_vocab))]
            model = Reverse105R1(new_vocab, core.engine.academy).to(core.rt.d)
            state = model.state_dict()
        prior_state = record['reverse_weights']
        prior_ids = {word: index for index, word in enumerate(prior_vocab)}
        for name, value in prior_state.items():
            if name not in state:
                continue
            if name in VOCAB_ROWS:
                for word, old_index in prior_ids.items():
                    new_index = model.ids.get(word)
                    if new_index is not None:
                        state[name][new_index].copy_(value[old_index])
            elif state[name].shape == value.shape:
                state[name].copy_(value)
        model.load_state_dict(state, strict=True)
        return model, dict(prior='NEXUS-105 stage-A plan-memory', prior_sha=PRIOR_105_SHA,
                           vocabulary=len(model.vocab),
                           architecture='128x2 + plan-context + dialogue-history memory')
    for name, value in base_state.items():
        if name not in state:
            continue
        if name in VOCAB_ROWS:
            for word, old_index in base_ids.items():
                new_index = model.ids.get(word)
                if new_index is not None:
                    state[name][new_index].copy_(value[old_index])
        elif state[name].shape == value.shape:
            state[name].copy_(value)
    model.load_state_dict(state, strict=True)
    return model, dict(prior='NEXUS-100R1 shared transducer', prior_sha=BASE_100R1_SHA,
                       vocabulary=len(model.vocab),
                       architecture='128x2 + plan-context + dialogue-history memory')
