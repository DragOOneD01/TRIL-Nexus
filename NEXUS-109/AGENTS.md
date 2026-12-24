# NEXUS-109

Compositional-factorial learning experiment: separate factor heads plus additive
factor embeddings for reverse conditioning, evaluated on one held-out factor
combination. Root TRIL-Nexus instructions apply.

- Holds out only `(containment, ask_owner, which_container, negative)` from study; all factor values and 15/16 combinations remain in study.
- Dev/exam use unseen owner/item/quantity vocabularies and include the held-out combination.
- Same 128x2 model size; additive factor embeddings condition the reverse encoder (no transformer growth).
- Flat joint-combination baseline trained with same architecture/data for control.
- No external LLM, frozen core untouched, promotion `NONE`.
- New outputs use fresh folders under `NEXUS-109/runs`.
