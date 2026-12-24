"""NEXUS-094 bidirectional frame translator with sequence realization and calibration.

The pointer decoder, vocabulary rows and marginal copy objective are reused from
NEXUS-093.  This module adds complete-sequence reverse realization, beam
hypotheses and a bidirectional teacher-forced score used only as a revisable
calibration signal.  It does not add a runtime answer table or a second
classifier.
"""

import math
import re

import torch

from language093 import (CAP, CONTROL, EXTRA, VOCAB_ROWS, Translator as Translator093,
                         flatten, literal, masked, read_frames, supervised, tokens)
from learner091r2 import parse as inventory
from nexus028r9_model import pointer_marginal_loss


def _batch(model, values):
    return torch.tensor([values], device=model.device)


def sequence_nll(model, source, target, direction, context):
    """Teacher-forced average NLL with OOV target tokens mapped to @unk.

    This mirrors ``language093.supervised`` for the existing pointer objective
    but is used only as a diagnostic and calibration signal.  An uncopyable
    out-of-vocabulary target token receives the existing @unk row for that
    scoring step; the @unk row is unmasked only on those steps so an unseen
    surface word does not turn the whole reverse score into a masked -inf
    penalty.  Training still uses the stricter historical supervision in
    ``language093.supervised``.
    """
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
        elif direction == '@fwd':
            use_copy = bool(any(hits))
            vocab_target = model.ids.get(word, 1)
        else:
            # Reverse: copy a literal that occurs in the formal source; otherwise
            # use its vocabulary row, or @unk when the word is outside the vocab.
            use_copy = bool(any(hits))
            vocab_target = model.ids.get(word, 1)
        copy_flags.append(use_copy)
        vocab_targets.append(vocab_target)
        matches.append(hits)
        prefix.append(len(model.vocab) + hits.index(True) if use_copy else vocab_target)
    ids = torch.tensor([prefix[:-1]], device=model.device)
    raw_scores = model.net.decode(memory, pad, ids)
    scores = masked(model, raw_scores, words, direction)
    if direction == '@rev':
        oov = [j for j, (word, hits) in enumerate(zip(target_words, matches))
               if not word.startswith('@') and not any(hits) and word not in model.ids]
        if oov:
            scores[0, oov, 1] = raw_scores[0, oov, 1]
    scores = torch.nan_to_num(scores, neginf=-1e9)
    return pointer_marginal_loss(
        scores, len(model.vocab),
        _batch(model, vocab_targets),
        _batch(model, copy_flags),
        _batch(model, matches),
        label_smoothing=0.0)


class Translator094(Translator093):
    """Same 081/R9 pointer transducer, with sequence-level reverse decoding."""

    @torch.no_grad()
    def realize_sequence(self, frames):
        """Realize all frames in one reverse pass so boundaries stay coherent."""
        if not frames:
            return ''
        flat = flatten(frames)
        if not flat or len(flat) >= CAP:
            return ''
        decoded = self.decode_line(flat, '@rev', self.context(None))
        if not decoded:
            return ''
        text = re.sub(r'\s+([.,!?])', r'\1', ' '.join(decoded))
        return text[:1].upper() + text[1:]

    # Compatibility with the historical Contact interface; it now uses the
    # complete sequence rather than one frame at a time.
    def realize_frames(self, frames):
        return self.realize_sequence(frames)

    @torch.no_grad()
    def frame_nll(self, text, frames, speaker='user'):
        """Teacher-forced forward NLL of a proposed frame sequence.

        The value is the existing pointer translator's own objective, not a new
        confidence classifier.  A non-finite score or a literal argument absent
        from the utterance means the proposal cannot be copied from the input.
        """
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
            value = sequence_nll(self, source, target, '@fwd', self.context(raw))
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def reverse_nll(self, frames, text, speaker='user'):
        """Teacher-forced reverse NLL of the observed text given frames."""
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
            value = sequence_nll(self, source, target, '@rev', self.context(None))
            number = float(value.detach())
            return number if math.isfinite(number) else float('inf')
        except Exception:
            return float('inf')
        finally:
            self.train(was_training)

    @torch.no_grad()
    def beam_hypotheses(self, text, speaker='user', width=4):
        """Bounded beam over legal forward frames for reconsideration traces."""
        source_text = 'TRIL: ' + text if speaker == 'tril' else text
        source = tokens(source_text)
        if not source or len(source) >= CAP:
            return []
        was_training = self.training
        self.eval()
        try:
            words, memory, pad = self.encode(source, '@fwd', self.context(source_text))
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
                    scores = masked(self, self.net.decode(memory, pad, batch)[0, -1],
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
                                       inventory=inventory(output),
                                       score=average, logprob=score,
                                       length=len(output),
                                       structure_valid=bool(frames))
            ranked = sorted(unique.values(), key=lambda item: item['score'], reverse=True)
            return ranked[:width]
        finally:
            self.train(was_training)

    def hypotheses(self, text, speaker='user'):
        result = super().hypotheses(text, speaker=speaker)
        stream = result.get('stream', [])
        frames = result.get('frames', [])
        result['structure_valid'] = bool(frames) and read_frames(stream) == frames
        return result

    @torch.no_grad()
    def analyze(self, text, speaker='user', width=3):
        """Score greedy and beam frame hypotheses with the existing objectives.

        The bidirectional score is the average of the translator's own forward
        and reverse teacher-forced NLLs.  It is a calibration signal over the
        existing transducer, not a new classifier.  The caller retains the
        original utterance and Frontier access regardless of the threshold.
        """
        was_training = self.training
        self.eval()
        try:
            greedy = self.hypotheses(text, speaker=speaker)
            candidates, seen = [], set()

            def add(candidate, source):
                frames = [list(frame) for frame in (candidate.get('frames') or [])]
                key = tuple(tuple(frame) for frame in frames)
                if key in seen:
                    return
                seen.add(key)
                if frames:
                    forward = self.frame_nll(text, frames, speaker=speaker)
                    reverse = self.reverse_nll(frames, text, speaker=speaker)
                    support = (0.5 * (forward + reverse)
                               if math.isfinite(forward) and math.isfinite(reverse)
                               else float('inf'))
                    valid = read_frames(flatten(frames)) == frames
                else:
                    forward = reverse = support = float('inf')
                    valid = False
                candidates.append(dict(
                    stream=list(candidate.get('stream') or []), frames=frames,
                    structure_valid=valid, forward_nll=forward, reverse_nll=reverse,
                    support=support, source=source))

            add(greedy, 'greedy')
            if width and width > 1:
                for beam in self.beam_hypotheses(text, speaker=speaker, width=width):
                    add(beam, 'beam')
            valid = [row for row in candidates if row['structure_valid']]
            selected = (min(valid, key=lambda row: (
                row['support'], 0 if row['source'] == 'greedy' else 1))
                if valid else None)
            threshold = getattr(self, 'calibration_threshold', None)
            supported = bool(selected is not None and threshold is not None
                             and selected['support'] <= threshold)
            return dict(text=text, speaker=speaker, greedy=greedy,
                        candidates=candidates, selected=selected,
                        threshold=threshold, supported=supported,
                        raw_frames=[list(frame) for frame in greedy.get('frames', [])],
                        structure_valid=bool(greedy.get('structure_valid')))
        finally:
            self.train(was_training)


def expanded(parent, rows, reserved_copy=()):
    """Grow the vocabulary from 093 while preserving every parent tensor."""
    additions = set(EXTRA)
    for row in rows:
        additions.update(tokens(row['text']))
    vocabulary = [*parent.vocab,
                  *sorted(additions - set(parent.vocab) - set(reserved_copy))]
    model = Translator094(vocabulary, parent.academy).to(parent.device)
    state = model.state_dict()
    with torch.no_grad():
        for name, value in parent.state_dict().items():
            if name in VOCAB_ROWS:
                state[name][:len(parent.vocab)].copy_(value)
            else:
                state[name].copy_(value)
    model.load_state_dict(state, strict=True)
    model.calibration_threshold = getattr(parent, 'calibration_threshold', None)
    model.calibration = getattr(parent, 'calibration', None)
    model.calibration_width = getattr(parent, 'calibration_width', 3)
    return model
