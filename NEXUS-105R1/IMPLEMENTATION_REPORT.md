# NEXUS-105R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `lessons105r1.py` | Prepared splits/seal with NEXUS-105R1 provenance |
| `reverse105r1.py` | Reverse105R1 history-context realizer, Hybrid105R1, stage-A prior loader |
| `cognition105.py` | Contact105 per-session dialogue history integration |
| `train105r1.py` | History-example construction, training, selection, checkpoint/restore |
| `exam105r1.py` | Cold-exam adapter patching Contact105 |
| `run.py` | Owner entry point with historical, 100R1 and stage-A pins |

## Integrity

NEXUS-100R1 base and NEXUS-105 stage-A selected checkpoint are pinned read-only.
Only the reverse model and history-context module learn; forward parser weights
are frozen. Promotion remains `NONE`.
