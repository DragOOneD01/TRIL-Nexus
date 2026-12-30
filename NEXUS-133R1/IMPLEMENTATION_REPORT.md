# NEXUS-133R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the logging fix and owner
command only; no evaluation or training was run by the coding agent.

## Cause

NEXUS-133 `run.py` defined `emit(stage, **fields)` but called it as
`emit('CASES', dict(...))` (and likewise for `SETUP`, `CHECKPOINTS`,
`EVALUATED`), producing:

```text
TypeError: log.<locals>.emit() takes 1 positional argument but 2 were given
```

## Fix

NEXUS-133R1 has a new immutable runner that calls `emit` with keyword
arguments.  It imports NEXUS-133 `probes133.py` and `transfer133.py` read-only;
evaluation logic, probes, frozen NEXUS-132 checkpoints (`parse-step-0512.pt`,
`reverse-step-0512.pt`) and metrics are unchanged.

## Files

- `run.py` — fixed runner.
- `AGENTS.md`, `README.md`, `DESIGN.md` — scope and notes.

The failed NEXUS-133 run at `NEXUS-133/runs/transfer-v1` remains preserved.
Promotion remains `NONE`; human semantic labels remain pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-133R1\run.py --device cuda --beam 16 --out .\NEXUS-133R1\runs\transfer-v1
```
