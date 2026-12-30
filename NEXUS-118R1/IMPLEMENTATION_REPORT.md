# NEXUS-118R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the fix and command; the
owner runs the evaluation. NEXUS-118 `runs/dynamic-v1` is preserved as the
failed run.

## Fix

NEXUS-118 wrote `summary.json` once inside the success block and then again
after the `try/except` block. `corpus091r3.write` opens with mode `x`, so the
second write raised `FileExistsError` after all six evaluations had already
completed. NEXUS-118R1 writes `summary.json` only once, after the final result
and seconds are known. All evaluation logic, variants, probes and
checkpoint-integrity checks are reused unchanged from NEXUS-118.

## Reused files

- `NEXUS-118/dynamic118.py`
- `NEXUS-118/probes118.py`

Their SHA-256 hashes are recorded in the new run manifest under
`reused_source`. New output goes under `NEXUS-118R1/runs/`; promotion remains
`NONE`.
