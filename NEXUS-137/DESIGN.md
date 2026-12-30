# NEXUS-137 design — harder diagnostic on existing checkpoints

NEXUS-136R4 saturated all four arms at 100% on its held-out attribute-item
composition exam.  NEXUS-137 asks whether the existing checkpoints differ on
harder, still fair probes, without retraining:

- **unseen_owner_copy**: pointer copy to fresh owner tokens;
- **paraphrase_lexeme**: actions expressed with unseen wording (evaluation-only
  relation rubric, human labels pending);
- **multi_clause_context**: context statement + query in one utterance;
- **context_introduced_lexeme**: new word explicitly introduced in context
  before the query (no zero-shot deduction requirement);
- **insufficient_ambiguous**: ambiguous/underspecified probes; justified
  abstention expected, forced commits reported separately.

Evaluates all existing checkpoints (4 arms x 256/512/1024/2048), real native
execution via frozen NEXUS-090R1/090R3 core, checkpoint/historical integrity,
11 native access regressions and native retention.

No training, no selection, no checkpoint changes; `promotion=NONE`.
