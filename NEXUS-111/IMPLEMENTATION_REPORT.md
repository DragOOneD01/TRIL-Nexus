# NEXUS-111 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus111.py` | Reuses NEXUS-110 balanced study read-only; generates fresh disjoint dev/exam vocabularies |
| `lessons111.py` | Prepared splits, held-out/pair/overlap checks and seal |
| `model111.py` | `Factor111` subclass, parse metrics, reverse beam search, frozen-parser beam evaluation |
| `train111.py` | Stage-A parse training, Stage-B reverse training with parse replay, frozen parser verifier, checkpoints |
| `exam111.py` | Separate-process cold exam comparing greedy, beam-top-reverse, parser-verified beam and beam-oracle |
| `run.py` | Owner entry point, fresh output guard, cold child command, report, archive |

## Integrity notes

- NEXUS-110 and earlier artifacts are read-only inputs.
- Study excludes the held-out combination; fresh dev/exam include it.
- NEXUS-110 exam is not reused because it was already opened; NEXUS-111 uses fresh vocabularies/partitions.
- No external LLM; 128x2; frozen core checked unchanged.
- Promotion remains `NONE`.
