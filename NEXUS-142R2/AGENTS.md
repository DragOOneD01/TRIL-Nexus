# NEXUS-142R2

Fix for the NEXUS-142R1 probe-data arithmetic typo. Root TRIL-Nexus
instructions apply; NEXUS-120..142R1 and all earlier artifacts/runs remain
read-only.

- R1 result exposed a probe bug: `maves-obs-1` had initial 7 + quantity 2
  observed final 10 (correct: 9). This made cumulative stage 2 inconsistent
  instead of confirming `add({gets,receives})`, so stage-3 retraction could
  not fire and provisional maves query refused.
- R2 provides a fresh `probes142.py` with `maves-obs-1` observed final 9,
  preserving all other stages/queries.
- Reuses NEXUS-142 modules read-only (`progressive142.py`, `inventory142.py`)
  and R1 runner fixes (stage_id diagnostics, relative archive paths).
- Same progressive evidence differentiation and pipeline-vs-HRL attribution
  protocol; failed/inconclusive NEXUS-142 and NEXUS-142R1 runs preserved.
- No training, no checkpoint modification, no external LLM, no internet.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-142R2/runs`.
