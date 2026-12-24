# NEXUS-100 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus100.py` | Offline paraphrase study corpus (same as NEXUS-099) |
| `lessons100.py` | Prepared splits, overlap and seal checks |
| `models100.py` | Factorized skeleton + topic + slot parser and top-k candidate generator |
| `train100.py` | From-scratch training, top-k/oracle metrics, conflict-aware calibration, checkpoints/resume |
| `exam100.py` | Cold-exam adapter plus top-k coverage reporting |
| `run.py` | Owner entry point with historical pins, cold child process, report and archive |

## Integrity

Historical 093/094/094R1/094R2/095/095R1/096/096R1/097/097R1 sources are pinned
read-only. No historical checkpoint is modified. Only NEXUS-100 model weights
learn. Promotion remains `NONE`; failures and regressions are reported honestly.
