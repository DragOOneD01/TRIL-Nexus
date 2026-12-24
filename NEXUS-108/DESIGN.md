# NEXUS-108 design notes

## Goal

NEXUS-107R2 got 100% on held-out arguments but all surface/factor combinations
were seen in study. NEXUS-108 tests a stronger claim: can factorized semantics
compose a **held-out combination** of known factor values?

## Held-out combination

- factor values seen in study: all intents, relations, structures and both
  polarities;
- novel combination in dev/exam: `@negative` + `@containment` across all four
  containment structures;
- arguments in dev/exam use unseen owner/item/quantity vocabularies;
- a flat model with one joint class head is trained on the same study rows and
  same 128x2 architecture; it cannot represent unseen joint combinations.

## Metrics

Overall and novel/seen split: `parse_exact`, per-factor accuracy, `arguments`
binding, `realize_semantic` roundtrip. Gates require ≥80% overall exact and
≥70% novel-combo exact for the factorized model, plus beating the flat baseline.
Promotion remains `NONE`.
