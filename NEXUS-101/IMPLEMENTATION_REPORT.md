# NEXUS-101 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `lessons101.py` | Prepared splits/seal with NEXUS-101 provenance |
| `reverse101.py` | ReverseModel101, HybridTranslator101, 100R1 base loader, English prior init |
| `train101.py` | English pretraining + reverse frame->English training, selection, restore |
| `exam101.py` | Cold-exam adapter reusing NEXUS-094 examination logic |
| `run.py` | Owner entry point with historical, NEXUS-100 and NEXUS-100R1 pins |

## Integrity

NEXUS-093 prior checkpoint and NEXUS-100R1 base checkpoint are pinned read-only.
Historical 093/094/094R1/094R2/095/095R1/096/096R1/097/097R1/100/100R1 sources
are pinned. Only the new reverse model weights learn. Promotion remains `NONE`.
