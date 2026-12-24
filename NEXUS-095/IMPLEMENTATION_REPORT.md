# NEXUS-095 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute training, examination
or any functional Python command. The owner runs the command in `README.md`.

## Implemented arms

- `TranslatorA`: separate forward and reverse 081/R9 transducers, warm-started
  from the protected NEXUS-093 parent; batched pointer supervision and replay.
- `TranslatorB`: compact larger 2-layer/dim-128 seq2seq transducer trained from
  scratch with the same vocabulary and data.
- `TranslatorC`: learned template classifier + learned slot pointer for forward,
  plus seq2seq reverse realization; templates are derived from training targets
  only and literal arguments are copied from source tokens.

## Parent and integrity

- Weight parent for A: NEXUS-093 owner-run step 2048
  (`5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`).
- B and C are trained from scratch on the same expanded vocabulary and same
  study data; no failed 094/094R1 weights are used as parent.
- Historical 093/094/094R1/094R2 sources are pinned in `run.py`.

## Interpretation

Compare arms on raw development forward/reverse/replay, calibrated commitments,
per-family cold-exam raw/grounded rates, false positives, realization fidelity,
dynamic controls, native retention and linguistic retention. Do not promote
from synthetic results; failures remain failures.
