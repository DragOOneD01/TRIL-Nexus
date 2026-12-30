# NEXUS-136R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared only the shape fix and command;
no training/evaluation was executed by the coding agent.

## Cause

`NEXUS-136/model136.py` used `query[None] @ state.transpose(-1,-2)`, yielding
3-D `[B,1,L]` pointer logits for owner/quantity, while `quantity_none` was 2-D
`[B,1]`; concatenation failed in `forward_batch`.

## Fix

NEXUS-136R2 has a fresh `model136.py` with 1-D query matmul:
- `owner_logits = self.owner_query @ state.transpose(-1,-2) / scale`;
- `quantity_token = self.quantity_query @ state.transpose(-1,-2) / scale`;
- same fix in `analyse_text`.

Reused read-only:
- `NEXUS-136R1/corpus136.py` (surface pair fix);
- `NEXUS-136/lessons136.py`, `train136.py`, `exam136.py`.

No old file changed; NEXUS-136 and NEXUS-136R1 failed runs preserved.
`promotion` remains `NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R2\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R2\runs\concept-acquisition-v1
```
