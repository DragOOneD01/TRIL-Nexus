# NEXUS-136R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared only the tensor-shape fix and
owner command; no training/evaluation was executed by the coding agent.

## Cause

`NEXUS-136/model136.py` `_pool` used 1-D query matmul against 3-D state,
leaving a singleton dimension in `action_logits`/`item_logits`/`attribute_logits`
(`[B,1,C]`). `F.cross_entropy` then expected target `[B,C]`.

## Fix

Fresh `NEXUS-136R3/model136.py`:
- `_pool`: explicit `state @ query.view(1, dim, 1)` then `squeeze(-1)`;
- `_pointer_logits`: same for owner/quantity pointer logits;
- both `forward_batch` and `analyse_text` use these methods.

Reused read-only:
- `NEXUS-136R1/corpus136.py`;
- `NEXUS-136/lessons136.py`, `train136.py`, `exam136.py`.

No old file modified; failed runs preserved. `promotion` remains `NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R3\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R3\runs\concept-acquisition-v1
```
