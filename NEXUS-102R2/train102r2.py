"""NEXUS-102R2 adapter: reuse NEXUS-102 training with device-safe score_rows."""

import rerank102r2 as _rr
import train102 as _base_train


_base_train.score_rows = _rr.score_rows
_base_train.VERSION = 'NEXUS-102R2'

fit = _base_train.fit
restore = _base_train.restore
