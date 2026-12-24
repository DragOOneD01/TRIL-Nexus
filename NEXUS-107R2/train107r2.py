"""NEXUS-107R2 training adapter: reuse NEXUS-107 with fixed reverse_loss."""

import model107r2 as _m2
import train107 as _base

_base.reverse_loss = _m2.reverse_loss
_base.VERSION = 'NEXUS-107R2'
fit = _base.fit
restore = _base.restore
