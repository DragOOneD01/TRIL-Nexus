# NEXUS-136R2

Tensor-shape fix for NEXUS-136/136R1. Root TRIL-Nexus instructions apply;
NEXUS-120..136R1 and all earlier artifacts remain read-only.

- NEXUS-136R1 failed during first training batch:
  `RuntimeError: Tensors must have same number of dimensions: got 3 and 2`
  at `model136.forward_batch()` quantity logits.
- Cause: `self.owner_query[None]` / `self.quantity_query[None]` produced 3-D
  pointer logits `[B,1,L]`; the pointer queries must be 1-D so logits are
  `[B,L]` / `[B,L+1]`.
- NEXUS-136R2 provides a fresh `model136.py` with that shape fix; reuses
  NEXUS-136R1 fixed `corpus136.py` and NEXUS-136 `lessons136.py`,
  `train136.py`, `exam136.py` read-only.
- Same 4 arms, 2048-update budget, model, curriculum and exam protocol.
- No old files modified; failed NEXUS-136/136R1 runs preserved.
- `promotion` remains `NONE`.
- New outputs use fresh folders under `NEXUS-136R2/runs`.
