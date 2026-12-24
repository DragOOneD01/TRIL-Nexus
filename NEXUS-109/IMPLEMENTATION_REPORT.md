# NEXUS-109 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus109.py` | Balanced factorial corpus with one held-out combination |
| `lessons109.py` | Prepared splits/seal and held-out checks |
| `model109.py` | Factor109 additive factor-embedding model, Flat109 baseline, losses/eval |
| `train109.py` | Training/selection for both models, checkpoint/restore |
| `exam109.py` | Separate-process cold exam comparing both models |
| `run.py` | Owner entry point and report |

## Integrity

Transformer fixed at 128x2; frozen core checked unchanged; no external LLM;
promotion remains `NONE`.
