# NEXUS-167R12R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Defect and fix

`NEXUS-167R12` failed before discovery at:

```text
from relational128 import LocalRelationalSelector
... from relational127 import public_leaf_behaviors
... import structural126
... from synth120 import _call_names, _definition, _expressions_by_size
ModuleNotFoundError: No module named 'synth120'
```

`synth120.py` exists in the frozen `NEXUS-120` directory; the missing piece
was its `sys.path` entry after `NEXUS-164B`/`NEXUS-146` path setup in the HRL
selector import chain. `NEXUS-167R12R1/run.py` is a new wrapper that inserts
`NEXUS-120` and the read-only `NEXUS-167R12` module directory into `sys.path`,
loads `NEXUS-167R12/run.py` as the unchanged base implementation, rebinds
`HERE`/`ROOT`/`VERSION` to the fresh R12R1 directory, and calls the base
`main()`. Cold-reload child invocations use the same wrapper and fresh
directory. No earlier file was edited.

## Files (all new)

- `NEXUS-167R12R1/run.py`: wrapper path fix + version/output rebinding.
- `NEXUS-167R12R1/AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Reused read-only

`NEXUS-167R12/run.py`, `hypothesis_runtime.py`, `exams167r12.py`,
`controls167r12.py`; frozen L/W/P/C/S/R10/R11 Tier-1/2/3/4 chain; NEXUS-168-AUDIT
design; frozen HRL Frontier checkpoints (NEXUS-007/005R7/006) and NEXUS-120
native VM/synthesis dependency.

## Scope

Only the import path fix and fresh output namespace changed. Same experiment,
same floors, same controls/ablations, same cold reload and retention gates,
`promotion=NONE`, capability `PARTIAL`/`FAIL`, protocol gates separate; human
semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R12R1\run.py --out .\NEXUS-167R12R1\runs\r12-discovery-r1-v1
```
