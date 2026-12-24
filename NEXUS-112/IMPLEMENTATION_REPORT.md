# NEXUS-112 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute the audit. The owner
runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `probes112.py` | Authored evaluation-only probes for lexical, contract, OOD, multi-frame and context suites |
| `audit112.py` | Runs all suites, confidence/abstention audit, contract and fidelity checks, writes `probes.json` evidence |
| `run.py` | Loads frozen checkpoints read-only from a source fit dir, runs audit, writes report/summary/archive |

## Integrity notes

- No training or parameter updates; NEXUS-111/111R1 checkpoints and prior runs remain read-only.
- Fresh lexical probe vocabulary is disjoint from study and prior splits.
- The `which_container` container-type information loss is reported explicitly as a schema gap, not hidden in the parse score.
- The frozen Stage-A parser is a learned verifier; human audit is `UNAVAILABLE`.
- No external LLM; promotion remains `NONE`.
