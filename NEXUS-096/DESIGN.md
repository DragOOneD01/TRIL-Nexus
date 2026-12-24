# NEXUS-096 design notes

## Hypothesis

NEXUS-095R1 showed three separate failures: raw forward generalization,
uncalibrated NLL support, and multi-claim reverse realization. This experiment
isolates the calibration/verification question without changing translator
weights:

- The arm-C modular parser provides natural parse probabilities (template
  log-probability and slot-pointer log-probabilities).
- `Contact094.grounded` is called in isolated in-memory sessions (no journal
  writes) to obtain formal response/evidence features from the frozen runtime.
- Response realization and roundtrip are measured separately from parse NLL.
- A small learned reranker combines these features on study candidates.
- Development calibrates the reranker threshold with zero-false-positive
  preference; the sealed exam is untouched until the cold child process.

## Constraints preserved

- The base checkpoint SHA is pinned to the NEXUS-095R1 arm-C artifact.
- No 069 symbolic solver is used in inference.
- No external LLM or runtime teacher.
- Candidate templates come from the trained base parser; no phrase lookup is
  added.
- HRL/Frontier remains the cognitive authority; the reranker only selects among
  translator hypotheses and can abstain.
- Historical 093/094/094R1/094R2/095/095R1 sources are pinned read-only.
