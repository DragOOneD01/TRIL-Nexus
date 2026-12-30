# NEXUS-132 independent human semantic audit

The run produces `cold-exam/semantic-preservation-human-audit.csv` with empty
`human_semantic_preserved` and `human_notes` columns.

## Columns

- `split` — `contrast_probe` or `sealed_exam`;
- `id` — probe/exam item identifier;
- `category` / `relation` — source category and gold fine relation;
- `gold_text` — original utterance;
- `gold_verb` — predicate in the original;
- `generated_text` — active model greedy output;
- `greedy_parse_exact`, `greedy_lexeme_preserved`, `greedy_exact_text` —
  automatic diagnostics only, not human labels;
- `human_semantic_preserved` — independent human label: `yes`, `no`, or
  `uncertain`;
- `human_notes` — brief reason, especially for `no`/`uncertain`.

## Human rubric

Judge the pair `gold_text` → `generated_text` directly, without consulting
the parser or the automatic columns:

- `yes` only if the generated utterance preserves the same fine relation
  (ownership, keeping, physical contact, holding, containment, storage,
  housing, or enclosure), roles, quantity, polarity and constraints;
- `no` if the fine relation, roles, quantity, polarity or constraints change;
- `uncertain` if the wording admits more than one reading.

Do not use the automatic parser result to justify `yes`. Do not edit model
outputs or gold text. Keep the original CSV immutable; write labels to a copy
with a fresh filename if needed. Independent human labels remain pending until
the owner completes this sheet.
