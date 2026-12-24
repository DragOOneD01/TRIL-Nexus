# NEXUS-113

Semantic Contract v2 experiment. Root TRIL-Nexus instructions apply.

- NEXUS-112 audit remains read-only.
- Queried-entity constraints are a generic set of `(attribute, value)` pairs, not a dedicated container slot. The initial attributes are `@type` and `@color`; values are copied from the utterance.
- `@which_container` is generalized to `@which_entity` across containment (`which red box ...`) and possession (`which person ...`) questions.
- Study has 18 templates, 288 rows, and 128 matched polarity pairs; held-out combination remains `(@ask_owner, @containment, @which_entity, @negative)`.
- Dev/exam use unseen entities, types and colors and include the held-out combination.
- Staged parse->reverse, 128x2, entity+constraint masking, frozen Stage-A parser verifier and beam verification reuse the validated NEXUS-111/112 mechanisms.
- No external LLM, no phrase-to-answer runtime lookup; frozen core checked unchanged; promotion remains `NONE`.
- New outputs use fresh folders under `NEXUS-113/runs`.
