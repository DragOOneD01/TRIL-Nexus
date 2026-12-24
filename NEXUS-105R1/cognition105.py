"""NEXUS-105R1 Contact105: grounded dialogue history for the language faculty."""

import math

from cognition094 import Contact094, number


class Contact105(Contact094):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.language_history = []

    def _realization_text(self, frames):
        method = getattr(self.model, 'realize_sequence_history', None)
        if method is not None:
            return method(frames, list(self.language_history))
        fallback = getattr(self.model, 'realize_sequence', None)
        if fallback is None:
            fallback = self.model.realize_frames
        return fallback(frames)

    def realization(self, frames):
        if not frames or self.model is None:
            return None, False
        text_out = self._realization_text(frames)
        roundtrip = (self.model.hypotheses(text_out, speaker='tril')['frames']
                     if text_out else [])
        verified = bool(text_out) and roundtrip == [list(frame) for frame in frames]
        forward = reverse = support = None
        if text_out and hasattr(self.model, 'frame_nll') and hasattr(self.model, 'reverse_nll'):
            try:
                forward = self.model.frame_nll(text_out, frames, speaker='tril')
            except Exception:
                forward = float('inf')
            try:
                reverse = self.model.reverse_nll(frames, text_out, speaker='tril')
            except Exception:
                reverse = float('inf')
            if math.isfinite(forward) and math.isfinite(reverse):
                support = 0.5 * (forward + reverse)
        return dict(text=text_out, roundtrip=roundtrip, verified=verified,
                    forward_nll=number(forward), reverse_nll=number(reverse),
                    support=number(support)), verified

    def speak(self, text, oracle=None, independent=None):
        event = super().speak(text, oracle=oracle, independent=independent)
        response = event.get('response') if isinstance(event, dict) else None
        if text:
            self.language_history.append(text)
        if response:
            self.language_history.append(response)
        if len(self.language_history) > 10:
            self.language_history = self.language_history[-10:]
        return event
