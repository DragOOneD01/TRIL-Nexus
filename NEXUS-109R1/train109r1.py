"""NEXUS-109R1 adapter: reuse NEXUS-109 training with fixed corpus and version."""

import train109 as _base

_base.VERSION = 'NEXUS-109R1'
fit = _base.fit
restore = _base.restore
