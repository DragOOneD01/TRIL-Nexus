# NEXUS-132 — DIAGNOSTIC

Production promotion — none.
Semantic Contract v3 fresh transducer: eight explicit fine-grained relations; new corpus and model trained from scratch; no v2 weights loaded.
Loss/gradient are optimization telemetry only; behavior, relation preservation, lexeme preservation, composition and causal controls are the evidence.
Teacher calls — 0; promotion — `NONE`.

## Contract v3 scope

- Relations: `@ownership`, `@keeping`, `@contact`, `@holding`, `@containment`, `@storage`, `@housing`, `@enclosure`.
- Every template expresses the relation through the predicate verb; v2 verbless templates are absent.
- Held-out combination: `(@ask_owner, @enclosure, @which_entity, @negative)`.
- Structured parser input mask hides open-class arguments/constraints and preserves function words and the predicate verb.
- Fresh dev/exam role, constraint and quantity vocabularies; no overlap with study surfaces.
- Human semantic audit labels are pending in `semantic-preservation-human-audit.csv`.

## Selected checkpoints (behavioral dev selection)
- Parse selection step: `512`.
- Reverse selection step: `512`.
- Selection does not use loss/gradient.


## Active parse (structural mask, primary)

Encoder: `structural`.

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 448 | 448 |
| Novel-combo parse exact | 16 | 16 |
| Seen-combo parse exact | 432 | 432 |
| Intent | 448 | 448 |
| Relation | 448 | 448 |
| Structure | 448 | 448 |
| Polarity | 448 | 448 |
| Constraints exact | 448 | 448 |
| Arguments bound | 448 | 448 |

### Active parse (structural mask, primary) by relation

| Relation | Parse exact | Total | Relation label correct |
|---|---:|---:|---:|
| @contact | 48 | 48 | 48 |
| @containment | 64 | 64 | 64 |
| @enclosure | 64 | 64 | 64 |
| @holding | 48 | 48 | 48 |
| @housing | 64 | 64 | 64 |
| @keeping | 48 | 48 | 48 |
| @ownership | 48 | 48 | 48 |
| @storage | 64 | 64 | 64 |

## Active parse (study-entity mask diagnostic)

Encoder: `entity_mask`.

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 2 | 448 |
| Novel-combo parse exact | 0 | 16 |
| Seen-combo parse exact | 2 | 432 |
| Intent | 217 | 448 |
| Relation | 442 | 448 |
| Structure | 210 | 448 |
| Polarity | 263 | 448 |
| Constraints exact | 320 | 448 |
| Arguments bound | 15 | 448 |

### Active parse (study-entity mask diagnostic) by relation

| Relation | Parse exact | Total | Relation label correct |
|---|---:|---:|---:|
| @contact | 0 | 48 | 48 |
| @containment | 0 | 64 | 58 |
| @enclosure | 0 | 64 | 64 |
| @holding | 0 | 48 | 48 |
| @housing | 0 | 64 | 64 |
| @keeping | 0 | 48 | 48 |
| @ownership | 2 | 48 | 48 |
| @storage | 0 | 64 | 64 |

## Frozen Stage-A parse anchor

Encoder: `structural`.

| Metric | Value | Total |
|---|---:|---:|
| Parse exact | 448 | 448 |
| Novel-combo parse exact | 16 | 16 |
| Seen-combo parse exact | 432 | 432 |
| Intent | 448 | 448 |
| Relation | 448 | 448 |
| Structure | 448 | 448 |
| Polarity | 448 | 448 |
| Constraints exact | 448 | 448 |
| Arguments bound | 448 | 448 |

### Frozen Stage-A parse anchor by relation

| Relation | Parse exact | Total | Relation label correct |
|---|---:|---:|---:|
| @contact | 48 | 48 | 48 |
| @containment | 64 | 64 | 64 |
| @enclosure | 64 | 64 | 64 |
| @holding | 48 | 48 | 48 |
| @housing | 64 | 64 | 64 |
| @keeping | 48 | 48 | 48 |
| @ownership | 48 | 48 | 48 |
| @storage | 64 | 64 | 64 |

## Sealed exam realization (frozen anchor verifier)

| Variant | Seen | Seen total | Novel | Novel total | Overall rate |
|---|---:|---:|---:|---:|---:|
| greedy | 432 | 432 | 16 | 16 | 1.0000 |
| greedy_lexeme | 432 | 432 | 16 | 16 | 1.0000 |
| greedy_exact_text | 432 | 432 | 16 | 16 | 1.0000 |
| beam_top_reverse | 432 | 432 | 16 | 16 | 1.0000 |
| beam_verified | 432 | 432 | 16 | 16 | 1.0000 |
| beam_lexeme_verified | 432 | 432 | 16 | 16 | 1.0000 |
| beam_oracle | 432 | 432 | 16 | 16 | 1.0000 |

Parser verifier for composition: `frozen NEXUS-132 Stage-A parse anchor`.

## Relation contrast probes

- Probes: `37`; relation pairs: `12`.
- Parser exact (active/anchor): `37` / `37`.
- Greedy parse exact (active/anchor): `37` / `37`.
- Greedy lexeme preserved: `37`; greedy exact text: `37`.
- Beam lexeme-verified any: `37`.
- Pairs: active parser both exact `12`; anchor parser both exact `12`; active distinct `12`; anchor distinct `12`; greedy both lexeme `12`; beam both lexeme `12`.

| Pair | Left/right relation | Parser both exact (anchor) | Parser distinct (anchor) | Greedy left | Greedy right | Greedy both lexeme |
|---|---|---:|---:|---|---|---:|
| ownership_vs_keeping | @ownership/@keeping | True | True | `nora owns 43 gems` | `nora keeps 43 gems` | True |
| ownership_vs_contact | @ownership/@contact | True | True | `nora owns 43 gems` | `nora grasps 43 gems` | True |
| ownership_vs_holding | @ownership/@holding | True | True | `nora owns 43 gems` | `nora holds 43 gems` | True |
| keeping_vs_contact | @keeping/@contact | True | True | `nora keeps 43 gems` | `nora grasps 43 gems` | True |
| keeping_vs_holding | @keeping/@holding | True | True | `nora keeps 43 gems` | `nora holds 43 gems` | True |
| contact_vs_holding | @contact/@holding | True | True | `nora grasps 43 gems` | `nora holds 43 gems` | True |
| containment_vs_storage | @containment/@storage | True | True | `the vault contains 47 beans` | `the vault stores 47 beans` | True |
| containment_vs_housing | @containment/@housing | True | True | `the vault contains 47 beans` | `the vault houses 47 beans` | True |
| containment_vs_enclosure | @containment/@enclosure | True | True | `the vault contains 47 beans` | `the vault encloses 47 beans` | True |
| storage_vs_housing | @storage/@housing | True | True | `the vault stores 47 beans` | `the vault houses 47 beans` | True |
| storage_vs_enclosure | @storage/@enclosure | True | True | `the vault stores 47 beans` | `the vault encloses 47 beans` | True |
| housing_vs_enclosure | @housing/@enclosure | True | True | `the vault houses 47 beans` | `the vault encloses 47 beans` | True |

## Human audit

- Sheet: `semantic-preservation-human-audit.csv`; independent human labels remain pending.


## Diagnostic gates

`{'parse_exact': True, 'novel_parse_exact': True, 'relation_class_floor': True, 'constraints_exact': True, 'arguments': True, 'parse_entity_mask': False, 'realize_greedy': True, 'realize_greedy_lexeme': True, 'realize_beam_verified': True, 'realize_beam_lexeme': True, 'novel_realize_greedy': True, 'novel_realize_greedy_lexeme': True, 'contract_pairs_parser_distinct': True, 'contract_pairs_greedy_lexeme': True, 'historical_unchanged': True}`

## Scope and limits

- Synthetic contract-v3 domain; not general language.
- This is a new contract-version diagnostic, not promotion; old NEXUS-115/116R1 artifacts remain frozen read-only.
- No external LLM, no phrase-to-answer lookup, no hidden symbolic solver replacing the learned transducer.
- Loss/gradient are not used as competence evidence or selection criteria.
- HRL Frontier authority is untouched; this component experiment does not substitute for HRL evidence access.
- Human semantic audit labels are not yet available; promotion remains `NONE`.

