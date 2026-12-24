# NEXUS-111

Staged parse->reverse experiment. Root TRIL-Nexus instructions apply.

- NEXUS-110 and all earlier versions remain read-only.
- Stage A trains the factorized parser only: entity-masked parse, factor-specific attention, matched polarity pairs, contrastive/invariance losses.
- Stage B starts from the selected Stage-A checkpoint and trains reverse realization with reverse loss + parse replay + reduced contrastive/invariance. A frozen Stage-A parser is kept as the verifier for realization.
- Cold examination compares greedy realization, beam top-reverse, parser-verified beam selection and beam oracle using the frozen Stage-A parser.
- Development and exam are freshly generated with disjoint vocabularies because the NEXUS-110 exam was already opened; the held-out combination remains `(@ask_owner, @containment, @which_container, @negative)`.
- No external LLM, no phrase table, no hardcoded solver; 128x2 model size; frozen TRIL core checked unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-111/runs`.
