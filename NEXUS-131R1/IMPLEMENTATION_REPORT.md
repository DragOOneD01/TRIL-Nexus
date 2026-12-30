# NEXUS-131R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the report fix and owner
command only; no execution or training was performed by the coding agent.

## Cause

NEXUS-131 `report()` iterated `item['result']['records']`, but `run.py` stored
only overall/by_category/by_polarity/error_classes/pairs in `summary`; records
were only in `results.json`.

## Fix

NEXUS-131R1 reuses NEXUS-131 evaluation functions/probes/checkpoints and adds
`records=evaluated['records']` to each checkpoint result passed to the report.
All evaluation behavior and metrics are unchanged.

## Files

- `run.py` — fixed runner reusing NEXUS-131 evaluation code read-only.
- `AGENTS.md`, `README.md`, `DESIGN.md` — scope and notes.

Promotion remains `NONE`.
