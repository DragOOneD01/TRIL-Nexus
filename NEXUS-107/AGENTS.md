# NEXUS-107

Factorized semantic translator experiment: `z = (intent, relation, structure)`
plus explicit neural copy/binding of owner, item and quantity. The root
TRIL-Nexus instructions apply.

- No external LLM, no Colab/remote service, no runtime teacher, no phrase table.
- Transformer size is fixed at 128x2 (same as NEXUS-100R1); no endless growth.
- Semantic factors are learned heads; concrete entity/item/quantity values are
  copied from the source by role pointers, never stored in the factors.
- Typed relation schema is an explicit interface schema, separated from runtime
  inference; no hardcoded phrase-to-answer lookup.
- Authored study/dev/exam splits use held-out owner/item/quantity vocabularies
  in dev/exam to test compositional transfer.
- Frozen TRIL core remains read-only; HRL/Frontier authority is untouched.
- New outputs use fresh folders under `NEXUS-107/runs`; promotion remains `NONE`.
