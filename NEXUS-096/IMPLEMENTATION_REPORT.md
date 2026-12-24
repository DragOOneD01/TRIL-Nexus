# NEXUS-096 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Files

| File | Responsibility |
|---|---|
| `rerank096.py` | Read-only base-C loader, top-k candidate generation, isolated formal verification features, learned reranker module and translator-compatible wrapper |
| `train096.py` | Study candidate generation, reranker training, development calibration, checkpoint/restore |
| `exam096.py` | Cold-exam adapter reusing NEXUS-094 examination logic with NEXUS-096 restore |
| `run.py` | Owner entry point with historical source pins, cold child process, report and archive |

## Integrity and limits

- Base hypothesis generator: NEXUS-095R1 arm-C step-2048 checkpoint, SHA
  `7e91a0cbef316aab1322ffd72552cb1312184779a8147dadabd7f5223431cc78`.
- Only the small reranker learns; base translator and cognitive core are frozen.
- Verification features are formal grounding/response features, not intent
  labels; they cannot guarantee semantic correctness when the parser proposes
  the wrong intent.
- The experiment reports failures, false positives and retention honestly and
  never promotes automatically.
