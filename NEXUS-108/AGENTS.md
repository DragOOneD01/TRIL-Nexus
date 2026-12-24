# NEXUS-108

Harder factorized semantic translator diagnostic. Root TRIL-Nexus instructions apply.

- Adds **polarity** to factorization: `z=(intent, relation, structure, polarity)` plus explicit copy/binding.
- Holds out the entire **negative containment** factor combination from study while all individual factor values remain seen; dev/exam use unseen owner/item/quantity vocabularies.
- Trains the same 128x2 model as factorized heads and as a **flat joint-combination baseline**; both use copy/binding.
- No external LLM, no phrase table, frozen core untouched; promotion `NONE`.
- New outputs use fresh folders under `NEXUS-108/runs`.
