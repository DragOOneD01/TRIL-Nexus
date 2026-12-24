# NEXUS-111R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute recovery, training
or examination. The owner runs a command from `README.md`.

## Fix

`NEXUS-111/model111.py` initialized `active` as `(prefix, score)` but appended
expanded/finished entries as `(score, prefix)`, and sorting/indexing mixed the
two. `NEXUS-111R1/model111r1.py` uses `(prefix, score)` consistently for
active, finished and decoded candidate pools. `evaluate_beam` is otherwise
unchanged.

## Recovery

The failed NEXUS-111 run stopped before its cold exam, so its prepared exam is
untouched and its checkpoints are valid. `train111r1.recover` reads the source
run's diagnostics to locate the preferred Stage-A/Stage-B checkpoints, verifies
hashes, evaluates dev with the fixed beam, then runs the cold exam in a child
process. Existing NEXUS-111 artifacts remain read-only; all new files and
reports go to `NEXUS-111R1/runs`.

## Files

| File | Responsibility |
|---|---|
| `model111r1.py` | fixed `beam_realize` and `evaluate_beam` |
| `train111r1.py` | training adapter (NEXUS-111R1 version) plus read-only recovery |
| `exam111r1.py` | cold exam with fixed beam and legacy checkpoint restore |
| `lessons111r1.py` | reuse NEXUS-111 prepared corpus checks |
| `run.py` | entry point with `all`, `recover` and `exam` modes |

Promotion remains `NONE`.
