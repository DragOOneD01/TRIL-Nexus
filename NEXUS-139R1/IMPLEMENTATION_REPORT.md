# NEXUS-139R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Fix prepared; coding agent executed nothing.

## Error fixed

NEXUS-139 failed in cold-reload child:
`AttributeError: 'str' object has no attribute 'read_bytes'` at
`checkpoint_unchanged = sha(info['path']) == info['sha256']`.
Fixed by wrapping with `Path(info['path'])` in both the cold-reload evaluator
and the final checkpoint gate.

## Files

- `NEXUS-139R1/run.py` — fresh runner with the path fix, importing NEXUS-139
  Step A/B/C modules read-only and using `VERSION = 'NEXUS-139R1'`.
- `NEXUS-139R1/AGENTS.md`, `README.md`, `DESIGN.md`,
  `IMPLEMENTATION_REPORT.md`.

## Guardrails unchanged

Direct-frozen NEXUS-136R4 step-2048 read-only; no training; no external LLM;
no internet; all 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1
access (11) and native retention checked; expected answers evaluator-only;
`promotion = NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-139R1\run.py --device cuda --out .\NEXUS-139R1\runs\steps-abc-v1
```
