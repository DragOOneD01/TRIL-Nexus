# NEXUS-133R1

Logging-only fix for NEXUS-133 transfer diagnostic. Root TRIL-Nexus
instructions apply; NEXUS-120..133 and all earlier artifacts remain read-only.

- NEXUS-133 failed before evaluation because `emit(stage, **fields)` was called
  with a positional dict in several logging calls.
- NEXUS-133R1 reuses NEXUS-133 `probes133.py` and `transfer133.py` read-only;
  evaluation, probes, frozen NEXUS-132 checkpoints and protocol are unchanged.
- Only the runner's `emit(...)` calls are fixed to keyword arguments.
- No training, no checkpoint changes, no external LLM, no HRL Frontier call;
  `promotion` remains `NONE`; human labels remain pending.
- New outputs use fresh folders under `NEXUS-133R1/runs`.
