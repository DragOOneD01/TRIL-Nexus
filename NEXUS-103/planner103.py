"""NEXUS-103 compositional planner + critic over the frozen NEXUS-100R1 model.

No transformer is enlarged.  The learned parser and realizer stay at their
existing 100R1 size (dim 128, 2 layers) and weights.  NEXUS-103 adds only a
small semantic planner: it proposes alternative compositional plans for a
multi-frame response (full sequence, contiguous splits, per-frame units), asks
the learned realizer to verbalize each unit, and a critic verifies round-trip
against the frozen parser and selects a verified realization.
"""

import math
import re
from pathlib import Path

import torch

from corpus091r3 import load, sha


BASE_100R1_SHA = '9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688'


def load_base_100r1(core, base_fit_dir):
    from train100r1 import restore as restore_base
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'factorial-topk':
        raise ValueError('NEXUS-103 requires a TRAINED_DIAGNOSTIC NEXUS-100R1 fit')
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


def _clean(text):
    return re.sub(r'\s+', ' ', text).strip()


class PlannerTranslator103:
    """Frozen 100R1 parser/realizer with a compositional realization planner."""

    def __init__(self, base_model, base_info=None):
        self.base = base_model
        self.base_info = base_info or {}
        self.calibration_threshold = getattr(base_model, 'calibration_threshold', None)
        self.calibration = getattr(base_model, 'calibration', None)
        self.top_k = getattr(base_model, 'top_k', 8)
        self.calibration_width = getattr(base_model, 'calibration_width', self.top_k)

    @property
    def device(self):
        return self.base.device

    def eval(self):
        self.base.eval()
        return self

    def train(self, mode=True):
        self.base.train(mode)
        return self

    def context(self, raw):
        return self.base.context(raw)

    def hypotheses(self, text, speaker='user'):
        return self.base.hypotheses(text, speaker)

    def analyze(self, text, speaker='user', width=None):
        return self.base.analyze(text, speaker, width)

    def propose(self, text):
        return self.base.propose(text)

    def realize(self, operations):
        return self.base.realize(operations)

    def beam_hypotheses(self, text, speaker='user', width=4):
        return self.base.beam_hypotheses(text, speaker, width)

    def frame_nll(self, text, frames, speaker='user'):
        return self.base.frame_nll(text, frames, speaker)

    def reverse_nll(self, frames, text, speaker='user'):
        return self.base.reverse_nll(frames, text, speaker)

    def _plans(self, frames):
        yield 'full', lambda: self.base.realize_sequence(frames)
        n = len(frames)
        if n <= 1:
            return
        for split in range(1, n):
            prefix, suffix = frames[:split], frames[split:]
            yield f'split-{split}', lambda p=prefix, s=suffix: ' '.join(
                part for part in (self.base.realize_sequence(p),
                                  self.base.realize_sequence(s)) if part)
        yield 'singletons', lambda: ' '.join(
            part for part in (self.base.realize_sequence([frame]) for frame in frames)
            if part)

    @torch.no_grad()
    def realize_sequence(self, frames):
        if not frames:
            return ''
        full = _clean(self.base.realize_sequence(frames))
        if len(frames) == 1:
            return full
        wanted = [list(frame) for frame in frames]
        full_roundtrip = (self.base.hypotheses(full, speaker='tril')['frames']
                          if full else [])
        full_verified = bool(full) and full_roundtrip == wanted
        best = full if full_verified else ''
        best_key = None
        if full_verified:
            nll = self.base.reverse_nll(frames, full, speaker='tril')
            best_key = (1, -(float(nll) if math.isfinite(float(nll)) else 1e9), 0)
        order = 0
        for name, build in self._plans(frames):
            order += 1
            if name == 'full':
                continue
            text = _clean(build())
            if not text:
                continue
            roundtrip = self.base.hypotheses(text, speaker='tril')['frames']
            if roundtrip != wanted:
                continue
            nll = self.base.reverse_nll(frames, text, speaker='tril')
            key = (1, -(float(nll) if math.isfinite(float(nll)) else 1e9), -order)
            if best_key is None or key > best_key:
                best, best_key = text, key
        return best if best else full

    def realize_frames(self, frames):
        return self.realize_sequence(frames)
