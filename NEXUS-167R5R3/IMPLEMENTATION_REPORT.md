# NEXUS-167R5R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from R5R2

```text
AttributeError: 'Namespace' object has no attribute 'fit_dir'
```

`NEXUS-167R5/run.py` used `args.fit_dir` in the read-only lineage/checkpoint
integrity section but did not define `--fit-dir` in argparse. The run had
already built the suite, acquired forms, taught memory, run hot/cold exams and
written cold-reload predictions before reaching this integrity block.

## Fix in fresh R5R3

- `run.py` wrapper reads NEXUS-167R5/run.py read-only in memory, inserts
  `parser.add_argument('--fit-dir', type=Path, default=DEFAULT_FIT)` after
  `--seed`, switches HERE/VERSION to R5R3, and delegates to main.
- Paths prefer NEXUS-167R5R2 corrected `letter_runtime` selfcheck wrapper and
  NEXUS-167R5 exams/runtime; no earlier file modified.
- All Stage-L explicit LetterConceptSpace exams, approved floors, no adapter/
  W/P/C, historical masked reference and promotion NONE unchanged.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R3\run.py --license-ack --out .\NEXUS-167R5R3\runs\orthographic-exams-r3-v1
```
