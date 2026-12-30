# NEXUS-136R2 design

NEXUS-136R1 prepared the corpus correctly but failed on the first training
batch in `model136.py`:

```text
forward_batch()
  quantity_logits = torch.cat([quantity_token, ...], dim=1)
RuntimeError: Tensors must have same number of dimensions: got 3 and 2
```

Cause: `self.owner_query[None] @ state.transpose(-1, -2)` and
`self.quantity_query[None] @ state.transpose(-1, -2)` produced `[B,1,L]`
instead of `[B,L]`.  NEXUS-136R2 gives fresh `model136.py` using
`self.owner_query @ state.transpose(-1, -2)` and
`self.quantity_query @ state.transpose(-1, -2)` in both `forward_batch` and
`analyse_text`.

No other semantic, corpus, training, budget or exam change is made.
`promotion` remains `NONE`.
