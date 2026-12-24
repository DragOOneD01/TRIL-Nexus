# NEXUS-115 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus115.py` | Open-predicate corpus with base-stem study and unseen third-person dev/exam forms |
| `lessons115.py` | Prepared splits, pair/held-out/overlap checks, predicate split seal |
| `model115.py` | `Factor115` argument-only mask + preserved predicate morphology, per-predicate-class parse metrics, faithful beam metric |
| `train115.py` | Staged parse->reverse training with predicate-floor and attribute-floor selection |
| `exam115.py` | Cold exam, contract probes, realization and open-lexeme diagnostics |
| `run.py` | Owner entry point, report and archive |

## Integrity notes

- NEXUS-114R1 and earlier artifacts are read-only.
- Role/constraint vocabularies are study-identical in dev/exam to isolate predicate transfer; no new weights beyond the compact 128x2 model.
- Completely unseen lexeme probes are diagnostic and not used for training or selection.
- No external LLM; frozen core checked unchanged; promotion remains `NONE`.
