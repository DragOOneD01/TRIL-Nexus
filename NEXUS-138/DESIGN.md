# NEXUS-138 design — larger harder confirmation test

NEXUS-137 suggested `direct-frozen` is best on 24 harder probes.  NEXUS-138
repeats the diagnostic with 48 new probes and more categories, on the same 16
NEXUS-136R4 checkpoints, to confirm or challenge that conclusion:

- unseen owner tokens across all four actions;
- unseen paraphrase wording across all four actions;
- one- and two-event multi-clause contexts;
- explicit in-context lexeme introduction (not zero-shot guessing);
- unseen numeric quantities with pointer copy;
- ambiguity/negation/insufficient evidence (abstention expected; no abstention
  head exists so forced commits are reported separately).

Inference-only; expected objectives/answers/worlds evaluator-only; no training
or checkpoint changes; historical core and 11 access/retention gates checked;
`promotion=NONE`.
