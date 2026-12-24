# NEXUS-107R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

`corpus107._rows_for` indexed `ENTITIES[split][relation]` with `'@possession'`
while the entity table uses `'possession'`. NEXUS-107R1 uses a fixed
`corpus107r1.py` (`relation[1:]`) and imports NEXUS-107 model/training code
read-only with checkpoint version `NEXUS-107R1`.

## Files

| File | Responsibility |
|---|---|
| `corpus107r1.py` | Fixed authored relation corpus |
| `lessons107r1.py` | Prepared splits/seal |
| `train107r1.py` | Version adapter reusing NEXUS-107 training |
| `exam107r1.py` | Cold-exam adapter |
| `run.py` | Owner entry point |

Promotion remains `NONE`.
