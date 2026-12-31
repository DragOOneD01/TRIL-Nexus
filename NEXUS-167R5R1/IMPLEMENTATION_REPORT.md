# NEXUS-167R5R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause

```text
KeyError: 'b1' in NEXUS-167R5/letter_runtime.py selfcheck
```

`LetterRuntime.predict` nests L2 under `predictions['L2_binding']` and L3 under
`predictions['L3_composition']`; selfcheck read `predictions['b1']` /
`predictions['c1']` directly. No exam/training ran before this selfcheck.

## Fix

- `letter_runtime.py` wrapper reexports all classes/functions read-only from
  NEXUS-167R5/letter_runtime.py and replaces only `selfcheck()` with the nested
  lookup (`predictions['L2_binding']['b1']`,
  `predictions['L3_composition']['c1']`).
- `run.py` wrapper executes NEXUS-167R5/run.py read-only with HERE/VERSION
  switched to NEXUS-167R5R1; exams167r5 read-only from NEXUS-167R5.
- All Stage-L logic, explicit LetterConceptSpace, approved floors, no W/P/C and
  no external adapter unchanged.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R1\run.py --license-ack --out .\NEXUS-167R5R1\runs\orthographic-exams-r1-v1
```
