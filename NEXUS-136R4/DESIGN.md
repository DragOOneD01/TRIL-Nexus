# NEXUS-136R4 design

NEXUS-136R3 still failed in `forward_batch()`:

```text
F.cross_entropy(action_logits, target['action'])
RuntimeError: Expected target size [8, 4], got [8]
```

Cause: `_pool` did `attention @ state` where attention is 2-D `[B,L]` and state
is 3-D `[B,L,D]`; PyTorch batched matmul broadcast left an extra singleton
dimension in pooled states and concept logits.

NEXUS-136R4 overrides `Factor136._pool` from NEXUS-136R3:

```python
return (attention.unsqueeze(-1) * state).sum(dim=1)
```

which is unambiguously `[B,D]`; action/item/attribute logits become `[B,C]`.
PyTorch `_pointer_logits` already returns `[B,L]`. No other change;
`promotion` remains `NONE`.
