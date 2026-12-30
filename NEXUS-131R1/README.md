# NEXUS-131R1 owner run guide

Revision fixing the NEXUS-131 report `KeyError: 'records'`. Evaluation logic,
probes, frozen checkpoints and metrics are identical to NEXUS-131.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-131R1\run.py --device cuda --beam 8 --out .\NEXUS-131R1\runs\component-v1
```

If the output folder exists, use a fresh name such as `component-v2`.
Promotion remains `NONE`.
