# NEXUS-116R2R1 owner run guide

Fixes the duplicate `row_index` keyword crash in `NEXUS-116R2/audit116r2.py`.
The audit logic is unchanged: frozen NEXUS-116R1 checkpoint, zero updates,
original strict metric, authored schema oracle, 20 semantic contrasts, and the
57-item human audit sheet (8 novel + 49 seen rejected).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2R1\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-116R1\runs\composed-v1 --out .\NEXUS-116R2R1\runs\audit-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
