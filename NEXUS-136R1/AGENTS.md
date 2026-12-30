# NEXUS-136R1

Fix for NEXUS-136 preparation crash. Root TRIL-Nexus instructions apply;
NEXUS-120..136 and all earlier artifacts remain read-only.

- NEXUS-136 failed during `corpus136.build()` with
  `KeyError: 'attr:red'` because study attribute/item pairs were built from
  concept IDs instead of attribute surfaces.
- NEXUS-136R1 provides a fresh `corpus136.py` that fixes `STUDY_PAIRS` to use
  attribute surfaces (`red/green/blue/yellow`) paired with object surfaces.
- Reuses NEXUS-136 `lessons136.py`, `model136.py`, `train136.py`,
  `exam136.py` read-only; architecture, arms, budget, selection, model and
  evaluation protocol are unchanged.
- No old files were modified; NEXUS-136 failed run remains preserved.
- No external LLM; no historical core weight changes; `promotion` remains
  `NONE`.
- New outputs use fresh folders under `NEXUS-136R1/runs`.
