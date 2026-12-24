# NEXUS-097 design notes

## Hypothesis

NEXUS-095R1/096R1 showed that calibration/reranking can improve commitment but
cannot overcome the parser's raw generalization ceiling (~59% general exam) on
a small authored study. NEXUS-097 tests whether a larger, systematically
recombined offline corpus raises the parser's raw generalization while keeping
the development and sealed examination unchanged.

## Data generation

- Deterministic seeds (`97001`, `97002`), no external model.
- Only train lexicons/patterns are used; new keys/values/names are disjoint
  from development and exam.
- Composed and multi-claim sequences increase structural coverage without
  introducing a runtime template or phrase lookup.
- The parser templates are derived from the training targets at training time,
  as in NEXUS-095R1 arm C.

## Training

- Same arm-C architecture and objective as NEXUS-095R1: modular parser forward
  + seq2seq reverse + legacy replay.
- 8 study examples + 2 legacy replay examples per step, up to 4096 steps.
- Development-only raw forward+reverse+replay selection and zero-false-positive
  threshold calibration.
- Cold examination in a separate child process; no exam data in training or
  selection.
- Historical 093/094/094R1/094R2/095/095R1/096/096R1 sources pinned read-only.
