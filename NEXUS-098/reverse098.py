"""NEXUS-098 reverse-only English realizer with a fixed forward parser.

The forward parser remains the read-only NEXUS-095R1 arm-C modular parser.
A separate reverse seq2seq transducer is trained only on frame sequence ->
English realization pairs.  A hybrid wrapper exposes the existing translator
interface so Contact094/exam code can use the fixed parser for understanding
and the new realizer for expression.
"""

import math
from pathlib import Path

import torch
from torch import nn

from language093 import CAP, flatten, literal, read_frames, tokens
from language094 import Translator094, sequence_nll
from nexus028r9_model import TransducerR9


class ReverseModel(Translator094):
    """Frame-sequence -> English seq2seq transducer trained from scratch."""

    def __init__(self, vocabulary, academy):
        nn.Module.__init__(self)
        self.vocab = vocabulary
        self.ids = {word: i for i, word in enumerate(vocabulary)}
        object.__setattr__(self, 'academy', academy)
        width = academy.model.norm2.normalized_shape[0]
        self.net = TransducerR9(len(vocabulary), dim=128, nhead=4, num_layers=2,
                                ff_dim=256, academy_dim=width, dropout=.10)
        self.revision = nn.Linear(6, 64, bias=False)


class HybridTranslator(Translator094):
    """Fixed forward parser + separately trained reverse realizer."""

    def __init__(self, base_parser, reverse_model, threshold=None, calibration=None):
        nn.Module.__init__(self)
        self.base_parser = base_parser
        self.reverse_model = reverse_model
        self.calibration_threshold = threshold
        self.calibration = calibration
        self.calibration_width = 3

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
        if not target or len(target) >= CAP or len(source) >= CAP:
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
