# NEXUS-167R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Fix

NEXUS-167 failed at import with:

```text
NameError: name 'curriculum153cr3' is not defined
```

because `NEXUS-167/run.py` used `import curriculum153cr3 as curriculum` and then
checked `Path(curriculum153cr3.__file__)`. R1 wrapper reads NEXUS-167/run.py
read-only, replaces exactly that one check with `Path(curriculum.__file__)`,
compiles/executes with `HERE`=`NEXUS-167R1` and `VERSION='NEXUS-167R1'`, and
delegates to the same `main()`. No earlier file edited; failed 167 run remains.

## Files

- `run.py`: wrapper implementing the exact one-line source correction in memory
  and R1 path/version switch.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R1\run.py --device cuda --license-ack --out .\NEXUS-167R1\runs\staged-real-r1-v1
```
