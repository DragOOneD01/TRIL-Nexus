# NEXUS-133R1 design

NEXUS-133 was implemented correctly for probe generation, frozen checkpoint
loading and evaluation, but its runner called the local `emit(stage, **fields)`
helper with a positional dictionary in four places (`CASES`, `SETUP`,
`CHECKPOINTS`, `EVALUATED`).  The first call failed before setup/evaluation.

NEXUS-133R1 copies only the runner into a fresh version folder and fixes those
calls to keyword arguments.  `probes133.py` and `transfer133.py` are imported
read-only from NEXUS-133; no probe, metric, checkpoint or inference behavior is
changed.  No training, no checkpoint modification, no HRL Frontier invocation;
`promotion` remains `NONE`.
