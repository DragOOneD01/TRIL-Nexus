# Independent human audit — reviewer instructions

Thank you for reviewing this small synthetic-language audit. You will see one
pair of sentences at a time. Judge them independently; no automated evaluator
scores are shown and no answer key is present in the interface.

## What you see

- **Gold**: the reference sentence.
- **Candidate**: the sentence produced by the system for the same intended
  content.

Minor punctuation differences (for example a missing final period) do not by
themselves make a candidate semantically or grammatically wrong for this
audit. Judge the words and sentence structure.

## Axis 1 — Semantic fidelity

Choose exactly one:

- **EQUIVALENT**: same meaning; no relevant information is lost, added or
  changed.
- **PARTIAL**: compatible meaning, but some information is lost or
  generalized (for example retaining less specificity, or a weaker/different
  lexical nuance).
- **AMBIGUOUS**: whether the meaning is preserved depends on context or on a
  defensible interpretation.
- **INCORRECT**: the meaning is changed, negated, contradicted, or clearly
  different.

Do not mark two expressions equivalent merely because they are often used as
paraphrases. Consider whether any information in the gold sentence is lost.

## Axis 2 — Linguistic correctness

Choose exactly one, independently of semantic fidelity:

- **GRAMMATICAL**: the candidate is well-formed English (allow ordinary
  punctuation/capitalization variation and judge the sentence as written).
- **MALFORMED**: the candidate is not well-formed English (for example broken
  agreement, bad word order, missing words or malformed negation).

A sentence can be semantically `EQUIVALENT` and still `MALFORMED`, or
semantically `INCORRECT` while being `GRAMMATICAL`.

## Workflow

1. Select one semantic label and one grammar label for the current item.
2. Optional notes can be added; click **Save note** or simply select a label
   (notes in the box are saved together with the selected label).
3. Use **Previous / Next** to navigate. Every selection is saved immediately
   to the separate CSV file:
   `NEXUS-116R2R4/runs/external-human-audit-v1.csv`.
4. Stop when the progress counter shows `57 / 57` complete.

Please do not inspect the upstream `NEXUS-116R2R1` audit files, owner labels or
automated scores before completing your review. The purpose is an independent
human judgment with anonymous item IDs.
