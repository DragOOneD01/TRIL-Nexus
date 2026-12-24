# NEXUS-110

Disentangled compositional-factorial experiment. Root TRIL-Nexus instructions apply.

- NEXUS-109R1 remains read-only.
- Study covers 15/16 factor combinations at 24 rows/template; held-out combination is `(@ask_owner, @containment, @which_container, @negative)`.
- Study adds 168 matched positive/negative counterfactual pairs for the seven paired structure/relation/intent groups already present in study; the held-out combination is never generated in study.
- Parse encoder masks owner/item/quantity tokens (including OOV tokens) to one generic placeholder so factor heads cannot rely on lexical identity or entity shortcuts.
- Factor model uses factor-specific attention pools, factor heads, additive factor embeddings for reverse context, supervised contrastive loss per factor, and paired invariance of intent/relation/structure representations across polarity.
- Flat baseline uses one joint combination head with the same entity masking and data.
- Same 128x2 model size; frozen core untouched; no external LLM; promotion remains `NONE`.
- New outputs must use fresh folders under `NEXUS-110/runs`.
