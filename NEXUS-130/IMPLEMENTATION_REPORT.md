# NEXUS-130 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared training arms, fresh split
preparation, cold-exam child, runner, documentation and owner command only;
no execution or training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `train130.py` | five arm trainers adapting frozen NEXUS-116R1 decomposed-realization training |
| `exam130.py` | fresh NEXUS-130 cold examination child |
| `run.py` | fresh prepared split, sequential arms, cold exam subprocesses, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse

- NEXUS-116R1 `train116r1.py`, `model116r1.py`, `realizer116.py`,
  `lessons116r1.py`, `corpus116r1.py` read-only.
- NEXUS-115 source checkpoint and study split read-only.
- NEXUS-113/corpus113.py contract and templates read-only.

## Guardrails

- fresh prepared dev/exam excluding prior prepared surfaces;
- no historical checkpoint/source modification;
- no external LLM/teacher;
- no production promotion (`NONE`);
- cold exam separate process with custody checks.
