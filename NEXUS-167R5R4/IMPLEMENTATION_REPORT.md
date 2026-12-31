# NEXUS-167R5R4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from R5R3

R5R3 report: all protocol/integrity/cold-reload gates true; only
`L1_mastery=False`, `all_exam_mastery=False`, capability FAIL.

- `LetterRuntime.predict` stores L1 predictions directly under flat ids
  (`l1-identity-*`, `l1-discrim-*`, `l1-unknown-*`), while the delivered
  evaluator read `predictions['L1_identity']`, `['L1_discrimination']`,
  `['L1_unknown']` → all L1 scores 0. Runtime predictions themselves were
  correct.
- L2 `positions_of` 98/100: builder computed expected empty positions for a
  chosen query letter assuming absence; in 2 random synthetic sequences that
  letter occurred later. Gold is now recomputed from the public sequence/query.

## Fix in fresh R5R4

- `exams167r5.py` wrapper reexports NEXUS-167R5/exams167r5.py read-only and
  overrides:
  - `evaluate`: normalizes flat L1 predictions into nested blocks before
    calling legacy evaluator;
  - `build_suite`: recomputes `positions_of` gold positions for all L2 public
    items.
- `run.py` wrapper adds `--fit-dir` (R5R3 fix) and switches HERE/VERSION to
  R5R4; uses R5R2 corrected letter_runtime selfcheck; no earlier file edited.
- No runtime/acquisition/memory/cold-reload/threshold/W-P-C/no-adapter changes.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5R4\run.py --license-ack --out .\NEXUS-167R5R4\runs\orthographic-exams-r4-v1
```
