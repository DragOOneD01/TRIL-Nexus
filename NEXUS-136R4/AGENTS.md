# NEXUS-136R4

Attention-pooling shape fix for NEXUS-136/136R1/136R2/136R3. Root TRIL-Nexus
instructions apply; NEXUS-120..136R3 and all earlier artifacts remain read-only.

- NEXUS-136R3 failed at first batch `F.cross_entropy(action_logits, ...)`
  with `Expected target size [8, 4], got [8]`.
- Cause: `_pool` computed 2-D `attention @ state` with 3-D batched state,
  leaving an extra singleton dimension; concept logits were `[B,1,C]`.
- NEXUS-136R4 overrides `_pool` using explicit weighted sum
  `(attention.unsqueeze(-1) * state).sum(dim=1)` -> `[B,D]`.
- Reuses NEXUS-136R3 model definitions (read-only), NEXUS-136R1 corpus,
  NEXUS-136 train/exam/lessons; same 4 arms, budget, model and protocol.
- No old files modified; failed runs preserved. `promotion` remains `NONE`.
- New outputs use fresh folders under `NEXUS-136R4/runs`.
