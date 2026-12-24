"""NEXUS-106 worker: plan-context reverse realizer with same 128x2 size."""

import math
import re
from pathlib import Path

import torch
from torch import nn

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha
from language093 import CAP, VOCAB_ROWS, flatten, read_frames, tokens
from language094 import Translator094, sequence_nll
from nexus028r9_model import TransducerR9


BASE_100R1_SHA = '9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688'
PRIOR_105_SHA = '5e4cbf08a6092fdffe838c5b0be7c29182fa2200992742b233065a8d9d903763'


class Reverse106(Translator094):
    def __init__(self, vocabulary, academy):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: index for index, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)
        self.plan_proj = nn.Linear(self.net.dim, width)
        self.plan_norm = nn.LayerNorm(width)

    def plan_context(self, source):
        width = self.net.academy_dim
        if not source:
            return torch.zeros(width, device=self.device)
        ids = torch.tensor([[self.ids.get(word, 1) for word in source]], device=self.device)
        pooled = self.net.word(ids)[0].mean(0)
        return self.plan_norm(self.plan_proj(pooled))

    @torch.no_grad()
    def realize_sequence(self, frames):
        if not frames:
            return ''
        flat = flatten(frames)
        if not flat or len(flat) >= CAP:
            return ''
        decoded = self.decode_line(flat, '@rev', self.plan_context(flat))
        if not decoded:
            return ''
        text = re.sub(r'\s+([.,!?])', r'\1', ' '.join(decoded))
        return text[:1].upper() + text[1:]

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
            value = sequence_nll(self, source, target, '@rev', self.plan_context(source))
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)


class Hybrid106(Translator094):
    def __init__(self, base_parser, reverse_model, base_info=None):
        nn.Module.__init__(self)
        self.base_parser = base_parser
        self.reverse_model = reverse_model
        self.base_info = base_info or {}
        self.calibration_threshold = getattr(base_parser, 'calibration_threshold', None)
        self.calibration = getattr(base_parser, 'calibration', None)
        self.top_k = getattr(base_parser, 'top_k', 8)
        self.calibration_width = getattr(base_parser, 'calibration_width', self.top_k)

    @property
    def device(self):
        return self.base_parser.device

    def eval(self):
        self.base_parser.eval()
        self.reverse_model.eval()
        return self

    def train(self, mode=True):
        self.base_parser.train(mode)
        self.reverse_model.train(mode)
        return self

    def context(self, raw):
        return self.base_parser.context(raw)

    def hypotheses(self, text, speaker='user'):
        return self.base_parser.hypotheses(text, speaker)

    def analyze(self, text, speaker='user', width=None):
        return self.base_parser.analyze(text, speaker, width)

    def propose(self, text):
        return self.base_parser.propose(text)

    def realize(self, operations):
        return self.base_parser.realize(operations)

    def beam_hypotheses(self, text, speaker='user', width=4):
        return self.base_parser.beam_hypotheses(text, speaker, width)

    def frame_nll(self, text, frames, speaker='user'):
        return self.base_parser.frame_nll(text, frames, speaker)

    def realize_sequence(self, frames):
        return self.reverse_model.realize_sequence(frames)

    def realize_frames(self, frames):
        return self.realize_sequence(frames)

    def reverse_nll(self, frames, text, speaker='user'):
        return self.reverse_model.reverse_nll(frames, text, speaker)


def load_base_100r1(core, base_fit_dir):
    from train100r1 import restore as restore_base
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'factorial-topk':
        raise ValueError('NEXUS-106 requires a TRAINED_DIAGNOSTIC NEXUS-100R1 fit')
    picked = result.get('selection') or {}
    path = Path(picked['path'])
    if sha(path) != BASE_100R1_SHA or picked.get('sha256') != BASE_100R1_SHA:
        raise ValueError('Base NEXUS-100R1 checkpoint is not the expected artifact')
    model, record = restore_base(path, core, BASE_100R1_SHA)
    if record.get('arm') != 'factorial-topk' or record.get('step') != 4096:
        raise ValueError('Base NEXUS-100R1 checkpoint metadata differs')
    model.eval()
    model.requires_grad_(False)
    return model, dict(fit_dir=str(fit), path=str(path), sha256=BASE_100R1_SHA,
                       version=record.get('version'), step=record.get('step'),
                       top_k=int(getattr(model, 'top_k', 8)),
                       calibration_threshold=getattr(model, 'calibration_threshold', None))


def make_worker(base_parser, core, study, replay, seed, prior_fit=None):
    base_vocab = list(base_parser.vocab)
    additions = set()
    for row in [*study, *replay]:
        additions.update(tokens(row['text']))
    vocabulary = [*base_vocab, *sorted(additions - set(base_vocab))]
    torch.manual_seed(seed)
    model = Reverse106(vocabulary, core.engine.academy).to(core.rt.d)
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
        if prior_vocab != vocabulary:
            vocabulary = [*prior_vocab, *sorted(set(vocabulary) - set(prior_vocab))]
            model = Reverse106(vocabulary, core.engine.academy).to(core.rt.d)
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
                           architecture='128x2 + plan-context + utterance RL policy')
    base_state = base_parser.state_dict()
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
                       architecture='128x2 + plan-context + utterance RL policy')
