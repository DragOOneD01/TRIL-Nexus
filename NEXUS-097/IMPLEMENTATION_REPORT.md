# NEXUS-097 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `corpus097.py` | Deterministic offline compositional study generator |
| `lessons097.py` | Prepared splits: generated study, unchanged NEXUS-094R1 development/reverse-development/exam, overlap and seal checks |
| `train097.py` | Arm-C parser + reverse training, development selection, calibration, checkpoints/resume |
| `exam097.py` | Cold-exam adapter reusing NEXUS-094 examination logic with NEXUS-097 restore |
| `run.py` | Owner entry point with historical source pins, cold child process, report and archive |

## Limits

- The generated corpus is synthetic authored language, not a human benchmark.
- It covers systematic slot/pattern recombinations; unseen lexical paraphrases
  and longer compositions remain an honest test.
- Reverse multi-claim realization may still be limited; the experiment reports
  every gate and failure.
- No automatic promotion; promotion remains `NONE`.
