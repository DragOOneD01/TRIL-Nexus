"""NEXUS-096R1 adapter: reuse NEXUS-096 training with corrected literal-validity feature."""

import rerank096r1 as _rr
import rerank096 as _base_rerank
import train096 as _base_train


_base_rerank.generate_candidates = _rr.generate_candidates
_base_train.generate_candidates = _rr.generate_candidates
_base_train.VERSION = 'NEXUS-096R1'

fit = _base_train.fit
restore = _base_train.restore
