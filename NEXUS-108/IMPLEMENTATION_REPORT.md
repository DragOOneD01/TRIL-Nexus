# NEXUS-108 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus108.py` | Harder authored corpus with polarity and held-out combinations |
| `lessons108.py` | Prepared splits, overlap/novel-combination checks |
| `model108.py` | Factor108, Flat108 baseline, losses, evaluation |
| `train108.py` | Training/selection for both models, checkpoint/restore |
| `exam108.py` | Separate-process cold examination comparing both models |
| `run.py` | Owner entry point and report |

## Integrity

Both models are fixed at 128x2. Frozen TRIL core is checked unchanged; no
external LLM and promotion remains `NONE`.
