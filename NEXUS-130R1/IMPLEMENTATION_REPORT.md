# NEXUS-130R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the split fix, runner,
cold-exam child, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `prepare130.py` | fresh split builder skipping exhausted template 6 and recording counts |
| `exam130.py` | fresh-split cold exam child using NEXUS-130R1 checkpoint version |
| `run.py` | runner for arms A/B/C/D/E with new prepared split and cold exams |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- `NEXUS-130/train130.py` read-only training arms; runtime version identifier
  set to `NEXUS-130R1` before saving/restoring fresh checkpoints.
- NEXUS-116R1/NEXUS-115/NEXUS-113 historical training/eval helpers read-only.

## Guardrails

- no historical artifacts changed;
- no external LLM/teacher;
- fresh dev/exam with template 6 explicitly skipped and documented;
- cold exam separate child process; promotion `NONE`.
