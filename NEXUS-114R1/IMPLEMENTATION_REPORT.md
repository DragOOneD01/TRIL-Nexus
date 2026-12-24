# NEXUS-114R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute the audit. The owner
runs the command in `README.md`.

## Fixes

- `epistemic114r1.py` separates `TRANSLATOR_FRAME_MAX = 2` (hypothesis support;
  allows synonym `have`/`own`) from `REALIZER_FRAME_MAX = 1` (strict generated
  realization fidelity). Verifier-conflict gap threshold stays 1.0.
- `probes114r1.py` gives the evidence-insufficient probe a non-empty unrelated
  native world (`vera has 3 apples`) so `core.try_native` returns
  `missing_world_knowledge` for the missing `figs` inventory.
- Reuses intact NEXUS-114 parser/evidence helpers and existing frozen core;
  no training, no binary head, no checkpoint changes.

## Files

| File | Responsibility |
|---|---|
| `probes114r1.py` | Corrected evidence probes; reuses other NEXUS-114 suites |
| `epistemic114r1.py` | Separated translator/realizer thresholds, verifier conflict guard, native evidence audit |
| `run.py` | Evaluation-only entry point and report |

Promotion remains `NONE`.
