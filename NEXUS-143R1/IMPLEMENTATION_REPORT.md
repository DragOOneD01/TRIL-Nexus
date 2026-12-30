# NEXUS-143R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Probe-world fix prepared; coding agent executed nothing.

## Findings from NEXUS-143

- Integrity and native gates passed: all 16 checkpoints, core unchanged,
  access 11/11, retention, recency controls, final zorb refusal, journal no
  answer keys.
- `zorb` attribute stream all 4 stages matched expectations.
- `blims` action stream all 4 stages matched expectations (add `{gets,receives}`,
  contradiction retraction).
- `quill` item stream was `inconsistent` at all stages because quill worlds had
  6 distinct inventory groups; native `quant086.plan_for` limit is 4 groups.
  Therefore every quill candidate had `native_executed=False`.

## Files in `NEXUS-143R1`

- `probes143.py` — fixed quill worlds reduced to 4 groups; all expectations
  unchanged.
- `run.py` — fresh runner (VERSION NEXUS-143R1) reusing NEXUS-143
  `induce143.py`, `inventory143.py` read-only.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-143R1\run.py --device cuda --out .\NEXUS-143R1\runs\roles-v1
```
