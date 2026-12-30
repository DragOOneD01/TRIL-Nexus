# NEXUS-142R1

Fix for NEXUS-142 first stage diagnostic collision. Root TRIL-Nexus instructions
apply; NEXUS-120..142 and all earlier artifacts/runs remain read-only.

- Error 1: `emit('STAGE', stage=stage['id'], ...)` conflicted with the `stage`
  positional parameter of the `log.emit` helper -> `TypeError: emit() got
  multiple values for argument 'stage'`. Fixed by sending diagnostic field
  `stage_id` instead.
- Error 2: archive warning `Duplicate name: source/NEXUS-142/reused/model136.py`
  because reused files with the same basename collided. Fixed by archiving
  reused files using their relative path from TRIL-Nexus root.
- Reuses NEXUS-142 modules read-only (`probes142.py`, `progressive142.py`,
  `inventory142.py`) and NEXUS-141/140/139 helpers read-only.
- Same progressive evidence differentiation and pipeline-vs-HRL attribution
  protocol; failed NEXUS-142 run remains preserved.
- No training, no checkpoint modification, no external LLM, no internet.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-142R1/runs`.
