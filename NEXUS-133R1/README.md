# NEXUS-133R1 owner run guide

Revision fixing the NEXUS-133 logging `TypeError`:
`log.<locals>.emit() takes 1 positional argument but 2 were given`.

The failed NEXUS-133 run remains preserved at
`NEXUS-133/runs/transfer-v1`.  NEXUS-133R1 reuses the same probes, frozen
NEXUS-132 checkpoints, evaluation code and protocol from NEXUS-133 read-only.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-133R1\run.py --device cuda --beam 16 --out .\NEXUS-133R1\runs\transfer-v1
```

If the output folder exists, use a fresh name such as `transfer-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`, `cases.json`,
`diagnostics.jsonl`, `manifest.json`, `semantic-preservation-human-audit.csv`
and `results.zip`.

No training, no checkpoint changes, no external LLM, no HRL Frontier call.
Human audit rubric: `NEXUS-133/HUMAN_AUDIT.md`; Frontier plan:
`NEXUS-133/HRL_NEXT.md`.  `promotion` remains `NONE`.
