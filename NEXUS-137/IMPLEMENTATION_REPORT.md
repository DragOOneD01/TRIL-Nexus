# NEXUS-137 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared only the read-only harder
diagnostic and owner command; no evaluation/training was executed by the coding
agent.

## Files

- `probes137.py` — 24 harder probes in 5 categories;
- `run.py` — loads 16 existing NEXUS-136R4 checkpoints, evaluates them,
  checks integrity/access/retention, writes report/archive;
- `AGENTS.md`, `README.md`, `DESIGN.md`.

## Reuse

Read-only: NEXUS-136R4/R3 model definitions, NEXUS-136R1 corpus, NEXUS-136
training helpers and evaluation code, NEXUS-090R1/090R3 native access and
retention. No old file modified.

## Guardrails

No training; no checkpoint changes; all 16 checkpoint sidecars verified;
correct objectives/answers/worlds evaluator-only; no external LLM; `promotion`
remains `NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-137\run.py --device cuda --out .\NEXUS-137\runs\harder-diagnostics-v1
```
