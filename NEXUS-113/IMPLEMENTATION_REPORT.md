# NEXUS-113 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus113.py` | Semantic Contract v2 corpus: generic constraints, @which_entity, mode pairs, fresh dev/exam, contract probes |
| `lessons113.py` | Prepared splits, pair/held-out/overlap validation and seal |
| `model113.py` | `Factor113` with constraint presence/value heads, semantic key including constraints and beam evaluation |
| `train113.py` | Staged parse->reverse training with parse replay, frozen parser verifier and checkpoints |
| `exam113.py` | Separate-process cold exam over 20-template exam plus contract-v2 probes |
| `run.py` | Owner entry point, report and archive |

## Integrity notes

- NEXUS-112 and earlier artifacts remain read-only.
- Constraints are generic `(attribute, value)` pairs with copied values; no dedicated container slot.
- Study excludes the held-out combination; dev/exam include it with unseen lexical values.
- No external LLM; 128x2 model; frozen core checked unchanged; promotion remains `NONE`.
