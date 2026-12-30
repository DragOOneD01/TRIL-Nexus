# NEXUS-136R4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared only the pooling fix and owner
command; no training/evaluation was executed by the coding agent.

## Cause

NEXUS-136R3 `_pool` used 2-D `attention @ state` with 3-D state, causing
`action_logits` shape `[B,1,C]` and `cross_entropy` target shape error.

## Fix

NEXUS-136R4 has a fresh `model136.py` that loads NEXUS-136R3 definitions
read-only and overrides `_pool` with explicit weighted sum
`(attention.unsqueeze(-1) * state).sum(dim=1)`.

Reused read-only:
- NEXUS-136R3 model definitions;
- NEXUS-136R1/corpus136.py;
- NEXUS-136/lessons136.py, train136.py, exam136.py.

No old file modified; failed runs preserved. `promotion` remains `NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R4\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R4\runs\concept-acquisition-v1
```
