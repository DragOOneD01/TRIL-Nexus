# NEXUS-147B-2R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no network,
training or evaluation executed.

## Failure diagnosed in NEXUS-147B-2

`REPORT.md`/`summary.json` show only `t1_provider_coverage: False`.
T1 exam accuracy 1.0, zero false accepts, early stop step 125 (475 steps saved);
T2 exam 85/85 labels, 18/18 native aggregate, 64/64 native standard, 3/3
unknown, early stop step 70 (330 steps saved). HTTP 429 rate limits from
Wikimedia hosts after burst requests reduced valid providers per term for
`bridge`, `owl`, `desk` (some to 1 provider: Datamuse only). Not a metric bug.

Additional minor report-only issue: T2 `dev_eval` displayed `null` because B2
report read `dev_eval` key whereas run stored `dev`.

## Files in `NEXUS-147B-2R1`

- `gateway147b2.py` — B2 gateway + bounded per-host pacing + retry on 429/503
  (max 5 attempts, Retry-After honored, wait <=10s); security boundary
  unchanged; no synthetic fallback.
- `run.py` — shim reusing NEXUS-147B-2 modules read-only; sets R1 version/path,
  caches fixed gateway before loading B2 runner, maps T2 `dev_eval` display.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails unchanged

No metric/gate threshold changed; no external LLM; no hardcoded answers; all
historical artifacts read-only; promotion NONE; human semantic audit pending.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output, live):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-2R1\run.py --device cuda --live --out .\NEXUS-147B-2R1\runs\b2-v1
```
