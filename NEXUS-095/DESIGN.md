# NEXUS-095 design notes

## Why A, B and C

NEXUS-094R2 showed that the frozen cognitive core grounds and executes formal
frames correctly (20/20 grounding, native inventory executed) while the neural
translator fails on multi-claim reverse realization and unseen forward
paraphrases. NEXUS-095 compares three learned translator options under the same
data, schedule, selection and sealed exam:

- **A**: preserve the 081/R9 lineage but separate forward/reverse transducers
  and train both with balanced batched pointer supervision. This tests whether
  the reverse multi-claim failure was interference/shared capacity.
- **B**: train a larger compact seq2seq from scratch on the same vocabulary and
  data. This tests whether capacity/initialization was the limiting factor.
- **C**: factor forward into a learned template classifier plus learned slot
  pointer, with the seq2seq transducer dedicated to reverse realization. This
  tests whether modular learned parsing is more sample-efficient than an
  end-to-end pointer transducer.

## No hardcoding

No status-to-phrase table, template-to-answer lookup, test-id condition or
runtime teacher is added. C's templates are generated from training targets by
replacing literal arguments with an internal `@slot` marker; the template
classifier and slot pointer are learned parameters. Literal arguments are
copied from source tokens. Reverse realization remains learned.

## Custody and evaluation

- Prepared study/development/reverse-development/exam are generated once from
  `lessons094r1.prepare`, preserving the NEXUS-094R1 split seals.
- The sealed exam is read only in the cold child process after training.
- Development selection uses raw forward+reverse+replay and calibration uses
  zero-false-positive preference, exactly as in NEXUS-094R1.
- All historical 093/094/094R1/094R2 files are pinned read-only.
- The translator is advisory only; HRL/Frontier access and independent evidence
  remain outside translator control.
- No automatic promotion; promotion stays `NONE`.
