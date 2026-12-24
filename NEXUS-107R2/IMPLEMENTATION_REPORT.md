# NEXUS-107R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fix

`model107.reverse_loss` built `hits` as a list of integer positions but used
`hits.index(True)` when forming the copy prefix, raising `ValueError: True is
not in list`. NEXUS-107R2 patches `train107.reverse_loss` to use `hits[0]` and
sets checkpoint version `NEXUS-107R2`; NEXUS-107/107R1 source remains read-only.

## Files

| File | Responsibility |
|---|---|
| `model107r2.py` | Fixed reverse loss |
| `train107r2.py` | Training adapter with fixed loss and version |
| `exam107r2.py` | Cold-exam adapter |
| `run.py` | Owner entry point |

Promotion remains `NONE`.
