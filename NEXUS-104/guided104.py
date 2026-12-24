"""NEXUS-104 HRL/Frontier-style generation-time critic over frozen 100R1.

No transformer is grown or retrained.  Response realization uses bounded reverse
beam search over the frozen realizer, then a parser/round-trip critic verifies
candidate text against the requested frame sequence and selects the lowest
reverse-NLL verified candidate.  This tests the historical 028R7 principle:
language decoding must be guided by verification, not only checked afterwards.
"""

import math
import re
from pathlib import Path

import torch

from corpus091r3 import load, sha
from language093 import CAP, flatten, masked


BASE_100R1_SHA = '9d183fee4febf6bce14206bc9a78e217083de187783dba56683128c6e269a688'
BEAM_WIDTH = 8


def load_base_100r1(core, base_fit_dir):
    from train100r1 import restore as restore_base
    fit = Path(base_fit_dir).resolve()
    result = load(fit / 'training.json')
    if result.get('status') != 'TRAINED_DIAGNOSTIC' or result.get('arm') != 'factorial-topk':
        raise ValueError('NEXUS-104 requires a TRAINED_DIAGNOSTIC NEXUS-100R1 fit')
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


def _text(output):
    if not output:
        return ''
    text = re.sub(r'\s+([.,!?])', r'\1', ' '.join(output))
    return text[:1].upper() + text[1:]


def _clean(text):
    return re.sub(r'\s+', ' ', text).strip()


class GuidedTranslator104:
    """Frozen 100R1 model with reverse beam search and parser-roundtrip critic."""

    def __init__(self, base_model, base_info=None, beam_width=BEAM_WIDTH):
        self.base = base_model
        self.base_info = base_info or {}
        self.beam_width = int(beam_width)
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

    def _beam_texts(self, frames):
        source = flatten(frames)
        if not source or len(source) >= CAP:
            return []
        base = self.base
        words, memory, pad = base.encode(source, '@rev', base.context(None))
        start, end = base.ids['@start'], base.ids['@end']
        beams = [([start], [], 0.0, False)]
        finished = []
        width = self.beam_width
        limit = min(CAP - 1, max(16, 2 * len(source) + 8))
        for _ in range(limit):
            active = [beam for beam in beams if not beam[3]]
            if not active:
                break
            expanded = []
            for prefix, output, score, _ in active:
                batch = torch.tensor([prefix], device=base.device)
                scores = masked(base, base.net.decode(memory, pad, batch)[0, -1],
                                words, '@rev')
                logp = scores.log_softmax(-1)
                k = min(width * 2, logp.numel())
                values, indices = torch.topk(logp, k)
                for value, index in zip(values.tolist(), indices.tolist()):
                    if value == float('-inf'):
                        continue
                    if index == end:
                        finished.append((prefix + [index], output, score + value, True))
                    else:
                        word = (base.vocab[index] if index < len(base.vocab)
                                else words[index - len(base.vocab)])
                        expanded.append((prefix + [index], [*output, word],
                                         score + value, False))
            if not expanded:
                break
            expanded.sort(key=lambda item: item[2] / (len(item[1]) + 1), reverse=True)
            beams = expanded[:width]
            if len(finished) >= width * 2:
                break
        texts = []
        seen = set()
        for _, output, score, _ in finished:
            key = tuple(output)
            if key in seen:
                continue
            seen.add(key)
            text = _clean(_text(output))
            if text:
                texts.append((score / (len(output) + 1), text))
        texts.sort(key=lambda item: item[0], reverse=True)
        return [text for _, text in texts[:width * 2]]

    @torch.no_grad()
    def realize_sequence(self, frames):
        if not frames:
            return ''
        wanted = [list(frame) for frame in frames]
        greedy = _clean(self.base.realize_sequence(frames))
        texts = [greedy] if greedy else []
        texts.extend(self._beam_texts(frames))
        unique, seen = [], set()
        for text in texts:
            if text and text not in seen:
                seen.add(text)
                unique.append(text)
        best = greedy
        best_nll = None
        if greedy:
            roundtrip = self.base.hypotheses(greedy, speaker='tril')['frames']
            if roundtrip == wanted:
                value = self.base.reverse_nll(frames, greedy, speaker='tril')
                best_nll = float(value) if math.isfinite(float(value)) else 1e9
        for text in unique:
            roundtrip = self.base.hypotheses(text, speaker='tril')['frames']
            if roundtrip != wanted:
                continue
            value = self.base.reverse_nll(frames, text, speaker='tril')
            nll = float(value) if math.isfinite(float(value)) else 1e9
            if best_nll is None or nll < best_nll:
                best, best_nll = text, nll
        return best or greedy

    def realize_frames(self, frames):
        return self.realize_sequence(frames)
