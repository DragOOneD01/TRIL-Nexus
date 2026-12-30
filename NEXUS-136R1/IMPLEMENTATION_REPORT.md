# NEXUS-136R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the corpus fix and owner
command only; no training or evaluation was executed by the coding agent.

## Cause

NEXUS-136 `corpus136.STUDY_PAIRS` built attribute names from the first field of
`ATTRIBUTES` (concept IDs such as `attr:red`) instead of the surface field
(`red`).  `_sentence_row` then failed at `ATTRIBUTE_BY_WORD[attr_name]`.

## Fix

NEXUS-136R1 has a new `corpus136.py` using attribute surfaces in
`STUDY_PAIRS`.  The rest of NEXUS-136 is reused read-only:

- `lessons136.py`, `model136.py`, `train136.py`, `exam136.py`;
- same 4 arms, 2048-update budget, model architecture, curriculum and cold
  examination.

The failed NEXUS-136 run remains preserved at
`NEXUS-136/runs/concept-acquisition-v1`.  No files were modified in place.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R1\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R1\runs\concept-acquisition-v1
```

Promotion remains `NONE`.
