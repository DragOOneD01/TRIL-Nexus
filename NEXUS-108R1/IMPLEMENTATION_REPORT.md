# NEXUS-108R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

`train108` imported `forward_loss` from `model108`, but NEXUS-108 defines
`forward_loss` as a method on `Factor108`/`Flat108`. NEXUS-108R1 installs a
module-level adapter forwarding to `model.forward_loss` and sets checkpoint
version `NEXUS-108R1`, reusing NEXUS-108 model/corpus read-only.

## Files

| File | Responsibility |
|---|---|
| `train108r1.py` | Module-level forward_loss adapter + version |
| `exam108r1.py` | Cold-exam adapter |
| `run.py` | Owner entry point |

Promotion remains `NONE`.
