# NEXUS-138 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared the probes, runner shim, docs
and owner command only; no evaluation/training was executed.

## Files

- `probes138.py` — 48 harder probes in 6 categories;
- `run.py` — shim reusing NEXUS-137 read-only runner/report on the same 16
  NEXUS-136R4 checkpoints with NEXUS-138 probes;
- `AGENTS.md`, `README.md`, `DESIGN.md`.

## Guardrails

No training; no checkpoint changes; checkpoint sidecars/integrity verified;
historical core, native access and retention checked; correct objectives/
answers/worlds evaluator-only; `promotion` remains `NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-138\run.py --device cuda --out .\NEXUS-138\runs\harder-confirmation-v1
```
