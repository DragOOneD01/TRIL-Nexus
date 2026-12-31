# NEXUS-167R5R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from R5R1

```text
selfcheck failed: runtime checks reconstruction=False, verify=False
```

The R5/R5R1 selfcheck fixture taught only `a/A/t` in the temporary letter space
but used candidate `['a','g']`. `OrthographicMemory.reconstruct` and
`verify_repair` resolved candidate forms and correctly failed closed on unknown
`g`, so the fixture expected `ok` while runtime abstained. Runtime/exam logic
was not at fault; the fixture assumed an untaught form.

## Fix in fresh R5R2

- `letter_runtime.py` wrapper reexports NEXUS-167R5/letter_runtime.py read-only
  and replaces only `selfcheck()` using candidates `['a','t']` vs `['t','t']`
  (both forms taught).
- `run.py` wrapper executes NEXUS-167R5/run.py read-only with HERE/VERSION
  switched to R5R2; exams167r5 read-only from NEXUS-167R5.
- Stage-L explicit LetterConceptSpace exams, approved floors, no adapter/W/P/C,
  historical masked reference and promotion NONE unchanged.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R2\run.py --license-ack --out .\NEXUS-167R5R2\runs\orthographic-exams-r2-v1
```
