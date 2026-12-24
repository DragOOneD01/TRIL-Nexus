# NEXUS-116R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Fixes relative to NEXUS-116

- Exam child no longer requires `--source-fit-dir` (arg validation fixed).
- Report safely guards absent metrics after a cold-exam failure.
- Implements the prioritized decomposed realization experiment instead of
  mutual-learning co-training.

## Files

| File | Responsibility |
|---|---|
| `corpus116r1.py` | Fresh dev/exam excluding NEXUS-115 and attempted NEXUS-116 prepared surfaces; study reused |
| `lessons116r1.py` | Split/pair/held-out/overlap checks and seal |
| `model116r1.py` | `Factor116R1` subclass of intact Factor115 architecture |
| `realizer116.py` | Sequence reverse loss, arbitrary-source greedy/beam decode, base+edit composed realization and faithful metrics |
| `train116r1.py` | Base realization + polarity edit + parser replay training, anchor source restore |
| `exam116r1.py` | Cold exam vs frozen NEXUS-115 anchor, contract and open-lexeme probes |
| `run.py` | Owner entry point, guarded report and archive |

Promotion remains `NONE`.
