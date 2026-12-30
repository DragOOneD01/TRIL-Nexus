# NEXUS-118R1 owner run guide

Revision of NEXUS-118. The NEXUS-118 `dynamic-v1` evaluation completed all
variants but crashed when writing `summary.json` twice (`FileExistsError`, since
`corpus091r3.write` uses exclusive open mode). NEXUS-118R1 writes `summary.json`
once after the evaluation and preserves the failed NEXUS-118 run untouched.

It reuses the confirmed NEXUS-118 dynamic-binding variants and 51 frozen probes
read-only; no training, no weight updates, no external LLM.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-118R1\run.py --device cuda --out .\NEXUS-118R1\runs\dynamic-v2
```

If the output folder exists, use a fresh name such as `dynamic-v3`.
Promotion remains `NONE`.
