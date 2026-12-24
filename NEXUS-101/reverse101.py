"""NEXUS-101 reverse realizer with English prior and fixed NEXUS-100R1 parser.

The forward parser is the read-only NEXUS-100R1 selected checkpoint.  Only the
separate reverse model learns: it is initialized from the NEXUS-093 owner-run
step-2048 transducer (mapped onto the expanded vocabulary), pretrained as an
English-only conditional language model on study/replay text, and then trained
on frame-sequence -> English realization pairs.
"""

import math
from pathlib import Path

import torch
from torch import nn

from cognition094 import PARENT_SHA
from corpus091r3 import load, sha
from language093 import CAP, VOCAB_ROWS, flatten, literal, read_frames, tokens
from language094 import Translator094, sequence_nll
from models095 import build_vocabulary


BASE_100R1_SHA = '9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688'


class ReverseModel101(Translator094):
    """NEXUS-093-sized reverse transducer with English prior initialization."""

    pass


class HybridTranslator101(Translator094):
    """Frozen NEXUS-100R1 parser + NEXUS-101 reverse realizer."""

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

    @torch.no_grad()
    def realize_sequence(self, frames):
        return self.reverse_model.realize_sequence(frames)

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
            value = sequence_nll(self.reverse_model, source, target, '@rev',
                                 self.reverse_model.context(None))
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)


def load_base_100r1(core, base_fit_dir):
    """Load the selected NEXUS-100R1 factorized parser read-only."""
    from train100r1 import restore as restore_base
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'factorial-topk':
        raise ValueError('NEXUS-101 requires a TRAINED_DIAGNOSTIC NEXUS-100R1 fit')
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


def make_reverse(core, old, study, replay, seed):
    """Expand vocabulary and initialize reverse from the protected NEXUS-093 prior."""
    vocabulary = build_vocabulary(old, [*study, *replay])
    torch.manual_seed(seed)
    model = ReverseModel101(vocabulary, old.academy).to(core.rt.d)
    old_state = old.state_dict()
    state = model.state_dict()
    old_ids = {word: index for index, word in enumerate(old.vocab)}
    copied_words = 0
    for name, value in old_state.items():
        if name in VOCAB_ROWS:
            for word, old_index in old_ids.items():
                new_index = model.ids.get(word)
                if new_index is None:
                    continue
                state[name][new_index].copy_(value[old_index])
                if name == 'net.word.weight':
                    copied_words += 1
        else:
            if name not in state or state[name].shape != value.shape:
                raise ValueError(f'Unsupported NEXUS-093 prior tensor: {name}')
            state[name].copy_(value)
    model.load_state_dict(state, strict=True)
    info = dict(prior='NEXUS-093 owner-run step 2048', prior_sha=PARENT_SHA,
                vocabulary=len(vocabulary), inherited_words=copied_words,
                added_words=len(vocabulary) - copied_words)
    return model, info


def english_texts(study, replay):
    """Unique study/replay English texts usable for English LM pretraining."""
    texts = sorted({row['text'] for row in [*study, *replay] if row.get('text')})
    chosen = []
    for text in texts:
        words = tokens(text)
        if 0 < len(words) < CAP:
            chosen.append(text)
    return chosen
