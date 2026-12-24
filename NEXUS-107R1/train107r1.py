"""NEXUS-107R1 adapter: reuse NEXUS-107 training with fixed corpus and version."""

import train107 as _base

_base.VERSION = 'NEXUS-107R1'
fit = _base.fit
restore = _base.restore
