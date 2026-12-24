# NEXUS-102R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

NEXUS-102R1 trained the study reranker on CPU (98 groups, 593 candidates, loss
0.0004117) and then failed during development calibration in
`rerank102.score_rows`: candidate features were moved to CUDA while the
reranker remained on CPU. NEXUS-102R2 adds `rerank102r2.score_rows`, moving
reranker/mean/std to `base_model.device` before scoring, and imports the rest of
NEXUS-102 read-only with checkpoint version `NEXUS-102R2`.

## Files

| File | Responsibility |
|---|---|
| `rerank102r2.py` | Device-safe `score_rows` wrapper |
| `train102r2.py` | Adapter reusing NEXUS-102 training with fixed `score_rows` and `VERSION='NEXUS-102R2'` |
| `exam102r2.py` | Cold-exam adapter |
| `run.py` | Owner entry point with fixed prepared validation and pins |
| `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md` | Version docs |
