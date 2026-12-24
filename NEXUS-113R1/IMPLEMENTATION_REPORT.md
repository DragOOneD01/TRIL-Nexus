# NEXUS-113R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the commands in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus113r1.py` | Original/shifted study variants plus fresh disjoint dev/exam vocabularies |
| `lessons113r1.py` | Split-aware seal, held-out, pair and overlap checks |
| `model113r1.py` | Re-exports the intact NEXUS-113 Factor113 and evaluation functions |
| `train113r1.py` | Attribute-floor-aware staged training; selectable active/frozen verifier and split |
| `exam113r1.py` | Cold exam with selected verifier, frozen-teacher reference metrics and contract probes |
| `run.py` | Owner entry point with `--split original|shifted` and `--verifier active|teacher` |

## Integrity notes

- NEXUS-113 and earlier artifacts are read-only.
- Both arms use fresh dev/exam vocabularies; the opened NEXUS-113 exam is not reused.
- Arm `original` tests verifier/selection alone; arm `shifted` tests split change under the fixed verifier; `teacher` remains an optional ablation.
- No external LLM; 128x2; frozen core checked unchanged; promotion remains `NONE`.
