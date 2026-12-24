# NEXUS-097R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus097r1.py` | Offline paraphrase corpus generator |
| `lessons097r1.py` | Prepared splits and custody checks |
| `train097r1.py` | User-only parser training, reranker training, calibration, combined checkpoint/restore |
| `exam097r1.py` | Cold-exam adapter reusing NEXUS-094 examination logic |
| `run.py` | Owner entry point with historical source pins, cold child process, report and archive |

## Integrity

Historical 093/094/094R1/094R2/095/095R1/096/096R1/097 sources are pinned.
Base weights remain NEXUS-093 parent; no historical checkpoint is modified.
Promotion remains `NONE`; failures and regressions are reported honestly.
