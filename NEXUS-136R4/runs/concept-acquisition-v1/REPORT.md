# NEXUS-136R4 — DIAGNOSTIC

Production promotion — none.
Concept-grounded language acquisition: learned concept memory + lexical association + HRL grounding.
NEXUS-136R4 fixes concept attention pooling shape; corpus R1 fix, architecture, arms, budget and protocol unchanged.
Arms: concept_first / direct x frozen native core / frozen native core + trainable NEXUS-136 HRL grounding adapter.
No external LLM; historical checkpoints, native core weights and all older artifacts are read-only.
Teacher calls — 0; promotion — `NONE`.

## Integrity and native HRL gates

- Historical core unchanged: `True`.
- NEXUS-090R1 native access regressions: `11`/`11`.
- Native retention match: `True`.
- Retention counts: `{'inventory': [48, 48], 'relation': [32, 32], 'conversation': [28, 28], 'math': [5, 5], 'transformations': [43, 43]}`.

## Cold exam (held-out attribute-object compositions)

| Arm | Selected step | Candidate recall | Objective exact | Native executed | Answer correct |
|---|---:|---:|---:|---:|---:|
| concept_first-frozen | 2048 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-trainable | 2048 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-frozen | 2048 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-trainable | 2048 | 100.0% | 100.0% | 100.0% | 100.0% |

### By action concept

| Arm | Action | Total | Candidate recall | Objective exact | Native executed | Answer correct |
|---|---|---:|---:|---:|---:|---:|
| concept_first-frozen | act:add | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-frozen | act:current | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-frozen | act:initial | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-frozen | act:sub | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-trainable | act:add | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-trainable | act:current | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-trainable | act:initial | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| concept_first-trainable | act:sub | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-frozen | act:add | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-frozen | act:current | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-frozen | act:initial | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-frozen | act:sub | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-trainable | act:add | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-trainable | act:current | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-trainable | act:initial | 24 | 100.0% | 100.0% | 100.0% | 100.0% |
| direct-trainable | act:sub | 24 | 100.0% | 100.0% | 100.0% | 100.0% |

## Selection (behavioral development)

- `concept_first-frozen`: step `2048`, dev objective exact `32/32`, answer correct `32/32`.
- `concept_first-trainable`: step `2048`, dev objective exact `32/32`, answer correct `32/32`.
- `direct-frozen`: step `2048`, dev objective exact `32/32`, answer correct `32/32`.
- `direct-trainable`: step `2048`, dev objective exact `32/32`, answer correct `32/32`.

## Diagnostic gates

`{'historical_core_unchanged': True, 'native_access_regressions': True, 'native_retention': True}`

## Scope and limits

- New concept-grounded candidate architecture; synthetic formal-inventory curriculum.
- Concept labels/surfaces are curriculum data; no hardcoded answer table at runtime.
- `frozen` keeps the native core read-only; `trainable` trains a new NEXUS-136 HRL grounding adapter, not historical core weights.
- Cold exam uses held-out attribute-item compositions of seen concepts; gold objectives/answers are evaluator-only.
- Successful native execution is not semantic certification; human semantic audit remains pending.
- `promotion` remains `NONE`; owner decision required before any promotion.

