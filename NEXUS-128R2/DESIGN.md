# NEXUS-128R2 design

Minimal immutable fix for NEXUS-128R1 runtime error.

## Cause

NEXUS-128R1 `run.py` called `emit('HRL_CONFIG', config)` while the
diagnostics helper has signature `emit(stage, **fields)`. Passing a dict as a
second positional argument raised
`TypeError: emit() takes 1 positional argument but 2 were given`.

## Fix

R2 changes the call to `emit('HRL_CONFIG', **config)`. No protocol, probes,
selector logic, journals, checkpoint or gates changed. NEXUS-128R1 files remain
read-only and its failed run is preserved. `promotion = NONE`.
