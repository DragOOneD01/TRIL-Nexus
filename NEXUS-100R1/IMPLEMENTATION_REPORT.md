# NEXUS-100R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `train100r1.py` | Fixed training (`make_model` unpack), metrics, calibration, restore |
| `lessons100r1.py` | Prepared splits/seal with NEXUS-100R1 provenance |
| `exam100r1.py` | Cold-exam adapter plus top-k coverage |
| `run.py` | Owner entry point with historical and NEXUS-100 pins |

## Integrity

NEXUS-100 sources and its failed run folder are preserved read-only and pinned.
Historical 093/094/094R1/094R2/095/095R1/096/096R1/097/097R1 sources remain
pinned. Only NEXUS-100R1 model weights learn. Promotion remains `NONE`.
