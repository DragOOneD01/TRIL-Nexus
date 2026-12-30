# NEXUS-118R1 — DIAGNOSTIC

Production promotion — none.
Dynamic entity binding with OOV predicate preservation; frozen checkpoints; inference-only.
Teacher calls — 0; training updates — 0.

## Checkpoint: NEXUS-115-parse

- Version: `NEXUS-115`; step: `512`; entity_words: 31; parameters: 1343034.
- Integrity before/after: `True`.

| Variant | Exact | Total | Rate |
|---|---:|---:|---:|
| original | 24 | 51 | 0.4706 |
| closed_class_known_verbs | 28 | 51 | 0.5490 |
| hybrid_structural | 47 | 51 | 0.9216 |

### By category

| Category | original | closed_class_known_verbs | hybrid_structural |
|---|---:|---:|---:|
| oov_predicates_seen_entities | 6/8 | 0/8 | 6/8 |
| seen_retention | 13/13 | 13/13 | 13/13 |
| unseen_entities | 0/15 | 15/15 | 15/15 |
| unseen_entities_oov_predicates | 0/8 | 0/8 | 8/8 |
| unseen_inflection_seen_entities | 5/7 | 0/7 | 5/7 |

- Diagnostics gates: `{'frozen_checkpoint_unchanged': True, 'historical_core_unchanged': True, 'hybrid_seen_retention': True, 'hybrid_unseen_entities': True, 'hybrid_unseen_entities_oov_predicates': True, 'hybrid_unseen_inflection': False, 'hybrid_oov_predicates_seen_not_worse': True}`.

## Checkpoint: NEXUS-116R1-composed

- Version: `NEXUS-116R1`; step: `256`; entity_words: 31; parameters: 1343034.
- Integrity before/after: `True`.

| Variant | Exact | Total | Rate |
|---|---:|---:|---:|
| original | 24 | 51 | 0.4706 |
| closed_class_known_verbs | 28 | 51 | 0.5490 |
| hybrid_structural | 46 | 51 | 0.9020 |

### By category

| Category | original | closed_class_known_verbs | hybrid_structural |
|---|---:|---:|---:|
| oov_predicates_seen_entities | 6/8 | 0/8 | 6/8 |
| seen_retention | 13/13 | 13/13 | 13/13 |
| unseen_entities | 0/15 | 15/15 | 15/15 |
| unseen_entities_oov_predicates | 0/8 | 0/8 | 7/8 |
| unseen_inflection_seen_entities | 5/7 | 0/7 | 5/7 |

- Diagnostics gates: `{'frozen_checkpoint_unchanged': True, 'historical_core_unchanged': True, 'hybrid_seen_retention': True, 'hybrid_unseen_entities': True, 'hybrid_unseen_entities_oov_predicates': True, 'hybrid_unseen_inflection': False, 'hybrid_oov_predicates_seen_not_worse': True}`.

## Scope note

This is a synthetic diagnostic language-interface experiment. It does not train, does not modify historical checkpoints and does not establish general language competence. Promotion remains NONE.

