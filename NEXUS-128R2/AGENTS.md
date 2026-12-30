# NEXUS-128R2

Fix for NEXUS-128R1 diagnostic call. Revision of NEXUS-128 (not NEXUS-144).
Root TRIL-Nexus instructions apply; NEXUS-120..143R1 and all earlier
artifacts/runs remain read-only.

- R1 error: `emit('HRL_CONFIG', config)` passed a positional dict to
  `emit(stage, **fields)` -> `TypeError: emit() takes 1 positional argument but
  2 were given`; fixed in R2 to `emit('HRL_CONFIG', **config)`.
- Same alternative-selection experiment: progressive evidence streams from
  NEXUS-142R2/143R1 read-only, candidate-local HRL Frontier selection via
  NEXUS-128/126 architecture, comparison with external baseline, final journal
  query checks, integrity/native gates.
- NEXUS-144+ remain reserved for natural-language problem; this is only
  NEXUS-128R2.
- No training, no checkpoint changes, no external LLM, no internet.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-128R2/runs`.
