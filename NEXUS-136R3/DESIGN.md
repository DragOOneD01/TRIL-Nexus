# NEXUS-136R3 design

NEXUS-136R2 failed in `model136.forward_batch()`:

```text
F.cross_entropy(action_logits, target['action'])
RuntimeError: Expected target size [8, 4], got [8]
```

`_pool` computed `query @ state.transpose(-1,-2)` with a 1-D query and 3-D
batched state; the resulting concept logits were `[B,1,4]` instead of
`[B,4]`.

NEXUS-136R3 uses explicit column-vector multiplication:
- `_pool`: `torch.matmul(state, query.view(1, dim, 1)).squeeze(-1)`;
- `_pointer_logits`: same for owner/quantity pointers.

This guarantees concept logits `[B,C]`, owner `[B,L]`, quantity `[B,L+1]`.
No other change; `promotion` remains `NONE`.
