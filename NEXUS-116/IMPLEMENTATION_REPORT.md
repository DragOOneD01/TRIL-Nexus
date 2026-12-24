# NEXUS-116 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training or
examination. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus116.py` | Reuses NEXUS-115 study; generates fresh dev/exam excluding prior NEXUS-115 prepared surfaces |
| `lessons116.py` | Split/pair/held-out/overlap checks and seal |
| `model116.py` | `Factor116` subclass of intact `Factor115` architecture |
| `train116.py` | Conservative mutual cycles with frozen NEXUS-115 anchor parser, accepted pseudo-pairs, source checkpoint restore |
| `exam116.py` | Cold exam versus fresh split and frozen anchor reference |
| `run.py` | Owner entry point, report and archive |

## Safeguards

- Only study frames generate mutual candidates; no dev/exam target usage.
- Frozen NEXUS-115 anchor parser plus frame mismatch/gap filters prevent the
  verifier reward-hack seen in NEXUS-113R1.
- Active parse preservation is checked against anchor and reported as a gate.
- No external LLM; 128x2; frozen core unchanged; promotion remains `NONE`.
