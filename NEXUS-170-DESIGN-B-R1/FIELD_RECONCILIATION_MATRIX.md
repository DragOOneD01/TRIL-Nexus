# NEXUS-170-DESIGN-B-R1 — Field Reconciliation Matrix

**Status:** `REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING` · DESIGN ONLY ·
`execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`training_calls: 0` · `inference_calls: 0` · `promotion: NONE`.

Machine-readable row definitions (classification, R1 contract resolution,
schema-or-lifecycle classification, fixture references, remaining limitations)
are in `field_reconciliation_matrix.json`. That file is authoritative for row
details and classification counts; this Markdown mirrors all **60 rows** and
links them to the revised contract.

Classifications: `MATCH`, `COMPATIBLE_EXTENSION`, `SEMANTIC_CONFLICT`,
`MISSING_LEARNER_CAPABILITY`, `MISSING_PROTOCOL_FIELD`,
`LIFECYCLE_REQUIREMENT`, `EVALUATOR_RESPONSIBILITY`, `UNRESOLVED`.

| ID | Scope / field | Classification | R1 resolution | Schema or lifecycle |
|---|---|---|---|---|
| F001 | envelope: protocol/version/schema_version | COMPATIBLE_EXTENSION | joint version `0.3-proposed-joint-r1` | schema const |
| F002 | envelope: op | MATCH | single canonical `op` enum; `operation` alias removed | schema enum |
| F003 | identity: request_id | SEMANTIC_CONFLICT | transport identity UUIDv4, not alias | schema pattern; lifecycle retry |
| F004 | identity: event_id | SEMANTIC_CONFLICT | distinct educational event identity required | schema pattern; lifecycle replay |
| F005 | identity: session/arm/experiment/learner/run | COMPATIBLE_EXTENSION | complete identity tuple required | schema shape; lifecycle equality |
| F006 | identity: seed | MATCH | nonnegative integer required/echoed | schema |
| F007 | envelope: budgets | SEMANTIC_CONFLICT | single budgets union; seconds canonical; `max_wall_ms` alias | schema shape; lifecycle unit check |
| F008 | envelope: architecture_baseline | COMPATIBLE_EXTENSION | baseline object + reset compatibility fields | schema shape; lifecycle hash |
| F009 | envelope: payload selection/unknown fields | MATCH | closed payloads, unknown fields rejected | schema |
| F010 | reset: baseline/core hash/isolation | SEMANTIC_CONFLICT | fresh arm_session required, declared baselines required | schema const; lifecycle reset |
| F011 | reset: declared_initial_baselines | COMPATIBLE_EXTENSION | all seven stage baselines required | schema |
| F012 | reset: response confirmation/hashes | COMPATIBLE_EXTENSION | `reset_confirmed: true` plus hashes | schema |
| F013 | teach: items/stage/track/target | SEMANTIC_CONFLICT | canonical `items`; `examples` alias removed | schema |
| F014 | teach: paired annotation requirement | SEMANTIC_CONFLICT | paired_annotation requires annotation; others forbid it | schema conditional |
| F015 | teach: supplied supervision vs grounding | MATCH | supplied annotation never grounded knowledge | schema labels; reporting docs |
| F016 | observe: observation_type conditional state fields | SEMANTIC_CONFLICT | before/after/tokens required for transition; other variants defined | schema conditional |
| F017 | observe: annotation forbidden | MISSING_PROTOCOL_FIELD | observation-only payload has no annotation field | schema closed object |
| F018 | observe: non-transition variants | COMPATIBLE_EXTENSION | single state/surface text/demonstration supported structurally | schema; native text unsupported |
| F019 | feedback: target_type and target references | SEMANTIC_CONFLICT | evidence-only vs commitment targets strictly separated | schema conditional |
| F020 | feedback: learner response/commitment provenance | MISSING_PROTOCOL_FIELD | learner-generated `lresp-*`/`cmt-*` identity required | schema patterns; lifecycle registry |
| F021 | feedback: requested_policy removed | SEMANTIC_CONFLICT | no tutor-directed cognitive policy field | schema closed; schema scan |
| F022 | feedback: feedback_kind values | SEMANTIC_CONFLICT | reported information kinds only; retraction directive removed | schema enum |
| F023 | feedback: public evidence/observation/material | COMPATIBLE_EXTENSION | typed public evidence/observation/explanatory material | schema |
| F024 | feedback: learner-owned revision record | SEMANTIC_CONFLICT | no `policy_outcome`; only learner revision flags | schema closed; lifecycle semantics |
| F025 | query: raw vs structured mutually exclusive | SEMANTIC_CONFLICT | `queryPayload` is `oneOf` raw-language or structured probe | schema oneOf |
| F026 | query: prohibited gold/interpretation in raw query | MISSING_PROTOCOL_FIELD | closed raw query rejects gold/interpretation fields | schema; free-text procedural |
| F027 | query: structured probe type/label/conditions | COMPATIBLE_EXTENSION | probe_type and diagnostic_label declared; fields conditional | schema conditional |
| F028 | query: response_text conditional accepted answer | MISSING_PROTOCOL_FIELD | accepted answer requires nonempty payload response_text | schema conditional; lifecycle attribution |
| F029 | query: raw-language capability limitation | MISSING_LEARNER_CAPABILITY | raw language honestly unsupported/abstain; no mandatory parser | schema status; capability docs |
| F030 | query: answer identity/provenance | MISSING_PROTOCOL_FIELD | answer requires learner_response_id + commitment_id | schema conditional |
| F031 | save: request payload | COMPATIBLE_EXTENSION | optional components/manifest/description; empty allowed | schema |
| F032 | save: response snapshot identity | COMPATIBLE_EXTENSION | snapshot pattern plus identity/hashes | schema |
| F033 | reload: manifest required | MISSING_PROTOCOL_FIELD | required full snapshot manifest | schema; lifecycle equality |
| F034 | reload: hash verification bypass removed | SEMANTIC_CONFLICT | `verify_hashes` field removed; always verify | schema closed; lifecycle verification |
| F035 | reload: identity mismatch fails closed | LIFECYCLE_REQUIREMENT | identity_match=false forces error statuses | schema conditional; lifecycle atomicity |
| F036 | inspect: diagnostic_only/allow-list | SEMANTIC_CONFLICT | allow-list enum; weights/gold rejected | schema |
| F037 | inspect: state_hash_unchanged | COMPATIBLE_EXTENSION | const true plus diagnostic_only const true | schema; actual hash lifecycle |
| F038 | response: four status dimensions | SEMANTIC_CONFLICT | transport/protocol/outcome/cognitive matrix; learner_outcome derived projection | schema conditionals; matrix doc |
| F039 | response: prohibited status combinations | MISSING_PROTOCOL_FIELD | contradictory combinations rejected (R09 etc.) | schema conditionals |
| F040 | response: answer produced vs scored | EVALUATOR_RESPONSIBILITY | no self-scoring/evaluator score fields; evaluator owns correctness | schema closed; evaluator custody |
| F041 | response: abstain/unsupported distinctions | MISSING_PROTOCOL_FIELD | insufficiency/contradiction/unsupported/resource/execution/protocol semantics | schema conditionals |
| F042 | response: operation-specific accepted mapping | COMPATIBLE_EXTENSION | accepted status mapped to operation result | schema conditionals |
| F043 | response: state hashes/read-only equality | LIFECYCLE_REQUIREMENT | before==after required for query/inspect; not schema-provable | lifecycle |
| F044 | response: evidence accounting | COMPATIBLE_EXTENSION | rejected reason required; consumed used flag true | schema item rules; lifecycle arithmetic |
| F045 | response: resource consumption | COMPATIBLE_EXTENSION | required steps/hrl/candidates/seconds/evidence count | schema; resource meter lifecycle |
| F046 | response: examination_mode read-only | MISSING_PROTOCOL_FIELD | query requires examination mode true/mutation false | schema conditional; lifecycle enforcement |
| F047 | examination: examiner custody/no evaluator cognition | EVALUATOR_RESPONSIBILITY | gold/scoring fields rejected; procedural leakage review | schema; evaluator responsibility |
| F048 | state: immutable/mutable/transient categories | LIFECYCLE_REQUIREMENT | transient cognition allowed; persistent mutation forbidden in exam | contract/lifecycle |
| F049 | state: snapshot identity/atomic cold restore | LIFECYCLE_REQUIREMENT | identity manifest, cold_process, fail-closed mismatch | schema manifest; lifecycle atomicity |
| F050 | lifecycle: referential integrity/replay/isolation | LIFECYCLE_REQUIREMENT | explicit lifecycle obligations; no implementation | lifecycle |
| F051 | autonomy: learner epistemic autonomy invariant | MISSING_LEARNER_CAPABILITY | educator informs; learner forms/evaluates/revises/justifies own conclusions | contract invariant; native partial |
| F052 | autonomy: commitment-linked reconsideration | MISSING_LEARNER_CAPABILITY | learner owns conflict/reconsideration; no tutor strategy | schema target; native gap |
| F053 | autonomy: HRL/Frontier evidence access | COMPATIBLE_EXTENSION | no parser/semantic veto; unsupported raw language not permanent restriction | contract invariant; integration gap |
| F054 | fairness: Arm D no-teaching semantics | SEMANTIC_CONFLICT | no additional exposure; baseline answers allowed; no forced abstention | contract/fairness docs |
| F055 | fairness: Arms A/B/C/D independent axes | COMPATIBLE_EXTENSION | order/supervision/exposure/prerequisites/resource separate | experimental docs |
| F056 | teaching: surface/annotation/world evidence | MATCH | evidence kinds remain distinct | schema typed refs |
| F057 | schema: executable entry points active | MISSING_PROTOCOL_FIELD | root `$ref` request/response/8 payload entry points | schema runner Tier 1 |
| F058 | schema: schema vs lifecycle/evaluator boundary | EVALUATOR_RESPONSIBILITY | every constraint classified | runner Tier 3 docs + lifecycle docs |
| F059 | validation: Tier 4/5 status | UNRESOLVED | Tier 4/5 NOT_RUN; requires adapter/approved experiment | runner reports NOT_RUN |
| F060 | historical: NEXUS-156A defect handling | MATCH | untouched, hash-verified, non-functional, no import | static hash/AST/import checks |

## Key resolved defects

- **F057**: parent root envelope lived only in `$defs` with no root `$ref`; R1
  provides executable `request_envelope.schema.json`,
  `response_envelope.schema.json`, and eight `schemas/ops/*.payload.schema.json`
  entry points referencing `common.defs.json`.
- **F014/F016/F019**: paired-annotation requirement, before/after observation
  required state fields, and feedback target requirement are now schema
  conditionals; covered by R05/R06/R07 and extra negatives.
- **F021/F034/F039**: tutor-directed `requested_policy` and reload
  `verify_hashes` bypass removed; accepted+protocol-violation prohibited.
- **F003/F004**: `request_id` and `event_id` are separate required identities
  (transport vs educational event), not aliases; retry idempotency is explicit
  lifecycle work.
- **F025/F026**: raw-language examination and structured native probes are
  mutually exclusive `oneOf` contracts; structured probes carry
  `diagnostic_label=structured_diagnostic_evaluation` and separate metrics.
- **F051/F054**: learner epistemic autonomy is explicit; Arm D permits answers
  from legitimately available baseline knowledge and does not force abstention.
