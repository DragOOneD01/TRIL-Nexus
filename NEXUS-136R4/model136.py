"""NEXUS-136R4 model: fixed concept pooling over batched token states.

Loads the NEXUS-136R3 model definitions read-only and overrides `_pool` so
attention (2-D [B,L]) times state (3-D [B,L,D]) is computed explicitly as
`(attention.unsqueeze(-1) * state).sum(dim=1)`, yielding [B,D].
"""

import importlib.util
import math
from pathlib import Path

import torch
from torch.nn import functional as F


_R3_PATH = Path(__file__).resolve().parent.parent / 'NEXUS-136R3' / 'model136.py'
_spec = importlib.util.spec_from_file_location('_nexus136r3_model', _R3_PATH)
_loaded = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_loaded)
for _name, _value in _loaded.__dict__.items():
    if not _name.startswith('__'):
        globals()[_name] = _value


class Factor136(_loaded.Factor136):
    def _pool(self, query, state, mask):
        query_column = query.view(1, self.dim, 1)
        logits = torch.matmul(state, query_column).squeeze(-1) / math.sqrt(self.dim)
        logits = logits.masked_fill(mask, -1e9)
        attention = F.softmax(logits, dim=-1)
        return (attention.unsqueeze(-1) * state).sum(dim=1)
