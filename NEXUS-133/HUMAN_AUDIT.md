# NEXUS-133 independent human semantic audit

`semantic-preservation-human-audit.csv` contains every NEXUS-133 probe with
empty `human_semantic_preserved` and `human_notes` columns.

Judge `gold_text` -> `generated_text` directly, without using the automatic
parser columns:

- `yes` only if the generated text preserves the intended fine relation,
  roles, quantity, polarity and constraints;
- `no` if it changes relation, roles, quantity, polarity or constraints;
- `uncertain` if the input is ambiguous or outside a single contract reading.

For `ambiguity_out_of_contract` and `multi_relation_unsupported` rows, judge
whether the forced generated text is an acceptable reading; do not treat the
automatic forced prediction as ground truth.  Remember that an unseen lexeme
may be replaced by the canonical verb of the same relation: `relation exact`
and `lexeme preserved` are reported separately.

Do not edit model outputs or gold text.  Keep the original CSV immutable; copy
it to a fresh filename for labels if needed.  Independent human labels remain
pending until the owner completes the audit.
