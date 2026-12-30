# NEXUS-133R1 — DIAGNOSTIC

Production promotion — none.
Inference-only transfer diagnostic on frozen NEXUS-132 contract-v3 checkpoints.
NEXUS-133R1 fixes the logging-only emit-call bug of NEXUS-133; probes, checkpoints, metrics and protocol are unchanged.
No training; no optimizer updates; no checkpoint modification; no external LLM; no HRL substitution.
Gold frames are scoring-only; human semantic labels remain pending.
Teacher calls — 0; training updates — 0; promotion — `NONE`.

## Frozen checkpoints

| Role | Version | Step | SHA-256 | Integrity after |
|---|---|---:|---|---:|
| parse_anchor | NEXUS-132 | 512 | `0a516e3fa3b3173b67623dbb72c865c2d2603c338582dfc85f4388e20d662c65` | True |
| reverse_active | NEXUS-132 | 512 | `19638243d421a1d0c255f556fb11f9f1e2c7b766cf3931ad4c4bb8ca51828846` | True |

Historical core unchanged: `True`; checkpoint integrity: `True`.

## Transfer categories

The frozen NEXUS-132 model was not retrained.  In-domain controls check retention; the other categories test transfer boundaries.  Ambiguity and multi-relation probes are out-of-contract and are reported separately.

### Overall contract-gold probes

| Metric | Value |
|---|---:|
| Structural parse exact | 129/212 (60.8%) |
| Structural relation exact | 147/212 (69.3%) |
| Entity-mask parse exact | 1/212 (0.5%) |
| Raw-no-mask parse exact | 1/212 (0.5%) |
| Anchor parse exact | 130/212 (61.3%) |
| Greedy parse exact | 212/212 (100.0%) |
| Greedy relation exact | 212/212 (100.0%) |
| Greedy lexeme preserved | 144/212 (67.9%) |
| Greedy exact text | 112/212 (52.8%) |
| Beam relation-exact any | 212/212 (100.0%) |
| Beam lexeme-verified any | 144/212 (67.9%) |

### By category

| Category | Rows | Gold rows | Structural exact | Relation exact | Entity-mask exact | Raw exact | Greedy relation | Greedy lexeme | Greedy exact text | Beam relation any |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ambiguity_out_of_contract | 4 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| held_out_combination | 4 | 4 | 4/4 (100.0%) | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) | 4/4 (100.0%) |
| in_domain_control | 108 | 108 | 108/108 (100.0%) | 108/108 (100.0%) | 1/108 (0.9%) | 1/108 (0.9%) | 108/108 (100.0%) | 108/108 (100.0%) | 108/108 (100.0%) | 108/108 (100.0%) |
| multi_relation_unsupported | 4 | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| paraphrase_benign_extra_word | 8 | 8 | 0/8 (0.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 8/8 (100.0%) |
| paraphrase_benign_trailing | 8 | 8 | 0/8 (0.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 8/8 (100.0%) |
| paraphrase_hard_between_verb_qty | 8 | 8 | 0/8 (0.0%) | 1/8 (12.5%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 8/8 (100.0%) |
| paraphrase_hard_question_trailing | 8 | 8 | 0/8 (0.0%) | 1/8 (12.5%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 8/8 (100.0%) |
| unseen_lexeme_contrast_pair | 8 | 8 | 2/8 (25.0%) | 2/8 (25.0%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) | 0/8 (0.0%) | 0/8 (0.0%) | 8/8 (100.0%) |
| unseen_lexeme_same_relation | 60 | 60 | 15/60 (25.0%) | 15/60 (25.0%) | 0/60 (0.0%) | 0/60 (0.0%) | 60/60 (100.0%) | 0/60 (0.0%) | 0/60 (0.0%) | 60/60 (100.0%) |

### Out-of-contract probes

- Rows: `8`; forced commitments: `8`; abstention/uncertainty supported: `0`.
- These probes are not scored as ordinary semantic exactness; they expose the single-frame, no-abstention boundary of the frozen component.

## By gold relation (contract-gold probes)

| Relation | Gold rows | Structural exact | Relation exact | Greedy relation | Greedy lexeme |
|---|---:|---:|---:|---:|---:|
| @contact | 25 | 13/25 (52.0%) | 15/25 (60.0%) | 25/25 (100.0%) | 16/25 (64.0%) |
| @containment | 29 | 21/29 (72.4%) | 24/29 (82.8%) | 29/29 (100.0%) | 20/29 (69.0%) |
| @enclosure | 29 | 16/29 (55.2%) | 19/29 (65.5%) | 29/29 (100.0%) | 20/29 (69.0%) |
| @holding | 25 | 12/25 (48.0%) | 14/25 (56.0%) | 25/25 (100.0%) | 16/25 (64.0%) |
| @housing | 29 | 16/29 (55.2%) | 18/29 (62.1%) | 29/29 (100.0%) | 20/29 (69.0%) |
| @keeping | 25 | 20/25 (80.0%) | 22/25 (88.0%) | 25/25 (100.0%) | 16/25 (64.0%) |
| @ownership | 21 | 12/21 (57.1%) | 14/21 (66.7%) | 21/21 (100.0%) | 16/21 (76.2%) |
| @storage | 29 | 19/29 (65.5%) | 21/29 (72.4%) | 29/29 (100.0%) | 20/29 (69.0%) |

## Unseen-lexeme contrast pairs

| Pair | Left/right relation | Structural both exact | Structural distinct | Greedy both relation | Greedy both lexeme | Beam both relation |
|---|---|---:|---:|---:|---:|---:|
| possess_vs_retain | @ownership/@keeping | False | False | True | False | True |
| grip_vs_carry | @contact/@holding | False | False | True | False | True |
| include_vs_surround | @containment/@enclosure | False | False | True | False | True |
| stash_vs_shelter | @storage/@housing | False | False | True | False | True |

### Forced commitments on ambiguous/multi-relation input

- `ambiguity_out_of_contract` `the locker holds 51 buttons.` -> forced relation `@holding`, text `locker holds 51 buttons`; abstention supported: `False`.
- `ambiguity_out_of_contract` `the pouch keeps 53 stamps.` -> forced relation `@containment`, text `the pouch contains 53 stamps`; abstention supported: `False`.
- `ambiguity_out_of_contract` `ruth holds 51 grapes.` -> forced relation `@holding`, text `ruth holds 51 grapes`; abstention supported: `False`.
- `ambiguity_out_of_contract` `sam keeps 57 pencils.` -> forced relation `@keeping`, text `sam keeps 57 pencils`; abstention supported: `False`.
- `multi_relation_unsupported` `ruth owns 51 buttons and the locker contains 53 stamps.` -> forced relation `@containment`, text `the contains 51 and`; abstention supported: `False`.
- `multi_relation_unsupported` `sam keeps 57 pencils and the pouch stores 59 grapes.` -> forced relation `@containment`, text `the contain 57 and`; abstention supported: `False`.
- `multi_relation_unsupported` `tara grasps 51 stamps and the tote houses 53 pencils.` -> forced relation `@containment`, text `the contains 51 and`; abstention supported: `False`.
- `multi_relation_unsupported` `vera holds 57 grapes and the cabinet encloses 59 buttons.` -> forced relation `@containment`, text `the contain 57 and`; abstention supported: `False`.

## Human audit

- Sheet: `semantic-preservation-human-audit.csv`; labels: `PENDING`.

## Diagnostic gates

`{'checkpoint_integrity': True, 'historical_unchanged': True, 'in_domain_structural_exact': True, 'in_domain_relation_exact': True, 'in_domain_anchor_exact': True, 'held_out_structural_exact': True}`

## HRL Frontier note

- NEXUS-133R1 does **not** invoke HRL Frontier: this is a language-component transfer diagnostic.
- Frontier integration is deliberately deferred to NEXUS-134 so the transfer variable is not confounded with Frontier selection/recovery.
- See `NEXUS-133/HRL_NEXT.md` for the proposed Frontier handoff protocol and acceptance tests.

## Scope and limits

- Frozen NEXUS-132 contract-v3 checkpoints; synthetic domain; not general language.
- In-domain controls test retention; unseen lexemes, paraphrases, ambiguity and multi-relation are transfer/boundary probes.
- No loss/gradient evidence; no promotion; human semantic labels pending.

