# NEXUS-102R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

`NEXUS-102/run.py` rejected `--mode all` without `--prepared` even though all
mode creates `prepared` under `--out`. NEXUS-102R1 validates `--prepared` only
for `exam` mode. NEXUS-102 source remains read-only and is imported from the
sibling version; the failed invocation produced no run directory.

## Files

| File | Responsibility |
|---|---|
| `run.py` | Owner entry point with fixed prepared validation and pinned base/historical checks |
| `AGENTS.md` | Version constraints |
| `README.md` | Owner command and inspection guide |
| `IMPLEMENTATION_REPORT.md` | This report |
