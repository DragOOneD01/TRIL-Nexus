# NEXUS-129 — DIAGNOSTIC

Production promotion — none.
Fresh in-contract language generalization + causal mask audit; frozen checkpoints; no training; no gold leakage.
Teacher calls — 0; training updates — 0.

## Probe suite

- Total probes: `49`; contrastive pairs: `8`.
- In-contract only: intent / relation / structure / polarity / owner / item / quantity / constraints @type,@color.
- Gold frames are scoring-only; mask proposal receives raw tokens only.

## Checkpoint: NEXUS-115-parse

- Version: `NEXUS-115`; step: `512`; parameters: `1343034`.
- Integrity before/after: `True`; hash: `4fd351122b4647512efdd375edb5ac33c764f4bf9ea491bd3188733e800fae86`.

| Variant | Exact | Total | Rate |
|---|---:|---:|---:|
| original | 10 | 49 | 0.2041 |
| closed_class_known_verbs | 34 | 49 | 0.6939 |
| hybrid_structural | 46 | 49 | 0.9388 |
| hybrid_mask_predicate_too | 3 | 49 | 0.0612 |
| raw_no_mask | 0 | 49 | 0.0000 |

### By category

| Category | original | closed_class_known_verbs | hybrid_structural | hybrid_mask_predicate_too | raw_no_mask |
|---|---:|---:|---:|---:|---:|
| contrast_color_constraint_color | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_item_item_identity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_owner_owner_identity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_polarity_polarity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_quantity_quantity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_relation_relation | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_role_role_intent | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_type_constraint_type | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| fresh_oov_predicates | 0/8 | 0/8 | 6/8 | 0/8 | 0/8 |
| fresh_seen_lexicon | 10/10 | 10/10 | 10/10 | 2/10 | 0/10 |
| fresh_unseen_entities | 0/8 | 8/8 | 8/8 | 1/8 | 0/8 |
| fresh_unseen_inflection | 0/7 | 0/7 | 6/7 | 0/7 | 0/7 |

### Contrastive pairs

| Variant | Both exact | Distinct predictions | Exact and distinct |
|---|---:|---:|---:|
| original | 0/8 | 3/8 | 0/8 |
| closed_class_known_verbs | 8/8 | 8/8 | 8/8 |
| hybrid_structural | 8/8 | 8/8 | 8/8 |
| hybrid_mask_predicate_too | 0/8 | 8/8 | 0/8 |
| raw_no_mask | 0/8 | 3/8 | 0/8 |

### Pair details (hybrid_structural)

| Pair | Contrast | Left | Right | Both exact | Distinct |
|---|---|---:|---:|---:|---:|
| owner_identity | owner | True | True | True | True |
| item_identity | item | True | True | True | True |
| polarity | polarity | True | True | True | True |
| quantity | quantity | True | True | True | True |
| relation | relation | True | True | True | True |
| constraint_type | type | True | True | True | True |
| constraint_color | color | True | True | True | True |
| role_intent | role | True | True | True | True |

### Causal mask ablations (aggregate exact)

| Ablation comparison | Exact difference |
|---|---:|
| hybrid_structural - original | +36 |
| hybrid_structural - closed_class_known_verbs | +12 |
| hybrid_structural - hybrid_mask_predicate_too | +43 |
| hybrid_structural - raw_no_mask | +46 |

- Historical core unchanged: `True`.

## Checkpoint: NEXUS-116R1-composed

- Version: `NEXUS-116R1`; step: `256`; parameters: `1343034`.
- Integrity before/after: `True`; hash: `e2e579c6307f391d2c564b40d6423cd8cfb1d924c57b36de92b80103e1a53fd9`.

| Variant | Exact | Total | Rate |
|---|---:|---:|---:|
| original | 10 | 49 | 0.2041 |
| closed_class_known_verbs | 34 | 49 | 0.6939 |
| hybrid_structural | 47 | 49 | 0.9592 |
| hybrid_mask_predicate_too | 3 | 49 | 0.0612 |
| raw_no_mask | 0 | 49 | 0.0000 |

### By category

| Category | original | closed_class_known_verbs | hybrid_structural | hybrid_mask_predicate_too | raw_no_mask |
|---|---:|---:|---:|---:|---:|
| contrast_color_constraint_color | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_item_item_identity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_owner_owner_identity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_polarity_polarity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_quantity_quantity | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_relation_relation | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_role_role_intent | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| contrast_type_constraint_type | 0/2 | 2/2 | 2/2 | 0/2 | 0/2 |
| fresh_oov_predicates | 0/8 | 0/8 | 7/8 | 0/8 | 0/8 |
| fresh_seen_lexicon | 10/10 | 10/10 | 10/10 | 2/10 | 0/10 |
| fresh_unseen_entities | 0/8 | 8/8 | 8/8 | 1/8 | 0/8 |
| fresh_unseen_inflection | 0/7 | 0/7 | 6/7 | 0/7 | 0/7 |

### Contrastive pairs

| Variant | Both exact | Distinct predictions | Exact and distinct |
|---|---:|---:|---:|
| original | 0/8 | 3/8 | 0/8 |
| closed_class_known_verbs | 8/8 | 8/8 | 8/8 |
| hybrid_structural | 8/8 | 8/8 | 8/8 |
| hybrid_mask_predicate_too | 0/8 | 7/8 | 0/8 |
| raw_no_mask | 0/8 | 3/8 | 0/8 |

### Pair details (hybrid_structural)

| Pair | Contrast | Left | Right | Both exact | Distinct |
|---|---|---:|---:|---:|---:|
| owner_identity | owner | True | True | True | True |
| item_identity | item | True | True | True | True |
| polarity | polarity | True | True | True | True |
| quantity | quantity | True | True | True | True |
| relation | relation | True | True | True | True |
| constraint_type | type | True | True | True | True |
| constraint_color | color | True | True | True | True |
| role_intent | role | True | True | True | True |

### Causal mask ablations (aggregate exact)

| Ablation comparison | Exact difference |
|---|---:|
| hybrid_structural - original | +37 |
| hybrid_structural - closed_class_known_verbs | +13 |
| hybrid_structural - hybrid_mask_predicate_too | +44 |
| hybrid_structural - raw_no_mask | +47 |

- Historical core unchanged: `True`.

## Scope note

This is a fresh synthetic language-interface generalization and causal-mask audit. It does not train, does not repair the historical NEXUS-116R1 pair_invariance bug, does not modify checkpoints and does not establish general language competence. Promotion remains NONE.

