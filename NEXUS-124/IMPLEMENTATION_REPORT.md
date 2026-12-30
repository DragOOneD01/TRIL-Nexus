# NEXUS-124 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared source, task oracle,
discovery protocol, documentation and owner command only; no execution or
training was performed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `tasks124.py` | frozen seed tasks, target/transfer tasks and control cases |
| `run.py` | seed acquisition, bounded hypothesis pool, target gap test, commit/ambiguity/abstain decisions, utility ablation, transfer, persistence, report/archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, run command and design |

## Reuse

- `NEXUS-120/synth120.py`: typed grammar, native VM search/verification,
  whole-root library add/save/load, holdout evaluation — read-only.
- `nexus015g.py`: native formal VM/Selector — read-only.
- Earlier versions and runs untouched; NEXUS-123 remains a frozen reference.

## What is new

- explicit seed library phase and gap target cases;
- bounded new-intermediate-procedure hypothesis pool with VM probe evaluation;
- behavioral-class ambiguity detection and no-commit ambiguity state;
- grounded abstention when no enabling intermediate exists;
- commit path with independent without-`h` ablation and transfer target;
- separate cost accounting for baseline, hypothesis tests, retry, ablation,
  transfer and total;
- persistence verification for seed and each case library.

No neural weights, no external LLM, no HRL integration; promotion remains
`NONE`.
