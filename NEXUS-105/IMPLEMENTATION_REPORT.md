# NEXUS-105 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus105.py` | Expanded study-only multi-frame response corpus |
| `lessons105.py` | Prepared splits/seal with NEXUS-105 provenance |
| `reverse105.py` | Reverse105 plan-context realizer, Hybrid105, 100R1 base loader |
| `train105.py` | Reverse training, development selection, checkpoint/restore |
| `exam105.py` | Cold-exam adapter reusing NEXUS-094 examination logic |
| `run.py` | Owner entry point with historical and NEXUS-100R1 pins |

## Integrity

NEXUS-100R1 base checkpoint and historical sources are pinned read-only. Only
the reverse model and plan-context module learn; forward parser weights are
frozen. Promotion remains `NONE`.
