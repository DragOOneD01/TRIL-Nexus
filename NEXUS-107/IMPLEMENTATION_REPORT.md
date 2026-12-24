# NEXUS-107 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus107.py` | Authored compositional relation corpus with disjoint split vocabularies |
| `lessons107.py` | Prepared splits/seal checks |
| `model107.py` | Factor107 factorized translator, factorization losses, evaluation |
| `train107.py` | From-scratch training, development selection, checkpoint/restore |
| `exam107.py` | Separate-process cold examination on held-out relation split |
| `run.py` | Owner entry point and report/archive |

## Integrity

Transformer size fixed at 128x2. Frozen TRIL core is loaded only for academy
width/device and checked unchanged. Promotion remains `NONE`.
