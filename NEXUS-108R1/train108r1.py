"""NEXUS-108R1 adapter: fix module-level forward_loss import on NEXUS-108 model."""

import model108 as _model

if not hasattr(_model, 'forward_loss'):
    _model.forward_loss = lambda model, row: model.forward_loss(row)

import train108 as _base

_base.VERSION = 'NEXUS-108R1'
fit = _base.fit
restore = _base.restore
