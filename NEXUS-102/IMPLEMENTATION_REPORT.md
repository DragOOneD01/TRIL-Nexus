# NEXUS-102 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `lessons102.py` | Prepared splits/seal with NEXUS-102 provenance |
| `rerank102.py` | Candidate features, Reranker102, RerankerTranslator102, 100R1 loader |
| `train102.py` | Study candidate grouping, listwise reranker training, calibration, checkpoint/restore |
| `exam102.py` | Cold-exam adapter reusing NEXUS-094 examination logic |
| `run.py` | Owner entry point with historical, NEXUS-100 and NEXUS-100R1 pins |

## Integrity

NEXUS-100R1 base checkpoint and historical 093/094/094R1/094R2/095/095R1/096/
096R1/097/097R1/100/100R1 sources are pinned read-only. Only the reranker
weights learn. Promotion remains `NONE`.
