# NEXUS-136R3

Pointer-pooling shape fix for NEXUS-136/136R1/136R2. Root TRIL-Nexus
instructions apply; NEXUS-120..136R2 and all earlier artifacts remain read-only.

- NEXUS-136R2 failed at first batch:
  `F.cross_entropy(action_logits, target['action'])` with
  `Expected target size [8, 4], got [8]`.
- Cause: 1-D query @ 3-D state left an extra singleton dimension; action logits
  were `[B, 1, C]`, not `[B, C]`.
- NEXUS-136R3 provides fresh `model136.py` with explicit column-vector pointer
  pooling (`_pool`, `_pointer_logits`), guaranteeing `[B, C]` concept logits and
  `[B, L]`/`[B, L+1]` pointer logits.
- Reuses NEXUS-136R1 fixed `corpus136.py` and NEXUS-136 `lessons136.py`,
  `train136.py`, `exam136.py` read-only; same 4 arms, 2048-update budget,
  model, curriculum and exam protocol.
- No old files modified; failed NEXUS-136/136R1/136R2 runs preserved.
- `promotion` remains `NONE`.
- New outputs use fresh folders under `NEXUS-136R3/runs`.
