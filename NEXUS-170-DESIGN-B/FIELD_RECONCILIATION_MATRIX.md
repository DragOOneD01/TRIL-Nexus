# NEXUS-170-DESIGN-B — Field Reconciliation Matrix

**Status:** `JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW` · DESIGN ONLY ·
joint approval PENDING · native conformance NOT_RUN · cognitive evaluation
NOT_RUN · `promotion=NONE`.

Machine-readable definitions (learner-side definition, evaluator-side
definition, native dependency, rationale, remaining gap, joint-approval flag)
are in `field_reconciliation_matrix.json`. This file is the review summary of
all **60 reconciled fields**; no side was silently chosen.

## Classification counts

| Classification | Count | Meaning |
|---|---:|---|
| `MATCH` | 4 | Equivalent existing field/definition |
| `COMPATIBLE_EXTENSION` | 22 | Additive/richer definition with lifecycle cross-check |
| `SEMANTIC_CONFLICT` | 18 | Different name/unit/status/meaning; explicit joint resolution required |
| `MISSING_LEARNER_CAPABILITY` | 5 | Native capability not currently validated/present |
| `MISSING_PROTOCOL_FIELD` | 10 | Integrity/accountability/isolation field or constraint missing or prose-only |
| `UNRESOLVED` | 1 | Requires joint decision / not settleable statically |

Counts are computed from the 60 rows F001–F060 in the JSON file (if recount
differs after edits, the JSON is authoritative).

## Envelope and naming (F001–F010)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F001 | protocol | COMPATIBLE_EXTENSION | Require evaluator `protocol='tril-nexus-educational-contract'`; carry new joint version |
| F002 | version / schema_version | SEMANTIC_CONFLICT | New joint version `0.2-proposed-joint` + `tril-educational-interface/0.2-proposed-joint`; old values require migration decision |
| F003 | op / operation | MATCH | Canonical `op`; optional `operation` alias equality check |
| F004 | request_id / event_id | SEMANTIC_CONFLICT | Canonical uuid4 `request_id`; optional `event_id` alias equal; replay ledger needed |
| F005 | session/experiment/learner/run IDs | COMPATIBLE_EXTENSION | Require evaluator `session_id` + learner `experiment_id`, `learner_id`, `run_id`; lifecycle mapping |
| F006 | arm_id | COMPATIBLE_EXTENSION | Require `arm_id`; bind arms A/B/C/D/ablation; enforce cross-arm isolation |
| F007 | seed | MATCH | Integer >=0; identity echo/reset/save/reload checks; paired-seed scheduler gap |
| F008 | budgets / resource_budget | SEMANTIC_CONFLICT | Union both sets; seconds canonical; wall_ms alias lifecycle-checked; unified meter gap |
| F009 | architecture_baseline / baseline_ref / expected_core_hash | SEMANTIC_CONFLICT | Require joint baseline object (identifier/core_hash/core_hashes) + evaluator baseline_ref/expected_core_hash equality checks |
| F010 | payload / additionalProperties | COMPATIBLE_EXTENSION | Keep `additionalProperties:false`; operation payload refs; unknown fields rejected |

## Reset (F011–F012)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F011 | reset mode/isolation/declared baselines | SEMANTIC_CONFLICT | Fresh `arm_session` + `fresh_memory=true` canonical; from_declared_baseline requires manifest verification; reset/baseline API missing |
| F012 | reset response hashes/identity | COMPATIBLE_EXTENSION | Retain evaluator state_hash/core_hash/arm/session/reset_confirmed; add state_hashes/protocol/cognitive outcome; canonical hash missing |

## Teach (F013–F015)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F013 | curriculum_track/examples vs items | SEMANTIC_CONFLICT | Canonical `items` wire array + required curriculum_track/stage/observed_form/target; `examples` alias; COGS→native lesson mapping missing |
| F014 | type/origin/observable/annotation/supervision/logical_form | COMPATIBLE_EXTENSION | Keep evaluator taxonomy and paired_annotation rule; explicitly supervision-only, never grounded acquisition; raw-text-to-native mapping missing |
| F015 | teach accounting/hashes | COMPATIBLE_EXTENSION | Retain offered/consumed/rejected counts+IDs/hashes; add item-level accounting/reasons + learner outcomes; adapter accounting missing |

## Observe (F016–F017)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F016 | observations text vs tokens/before/after | SEMANTIC_CONFLICT | Joint supports `world_state` (tokens+before+after) for native R12; `surface_text` explicitly unsupported/abstain; no parser hidden |
| F017 | observe accounting/hashes | COMPATIBLE_EXTENSION | Retain counts/IDs/hashes; add item-level processed/consumed/rejected/reasons + evidence_need; no unified emitter |

## Feedback (F018–F020)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F018 | feedback target evidence vs previous commitment | SEMANTIC_CONFLICT | Keep target_evidence_id; add target_commitment_id/previous_event_id/commitment_ref/public_evidence_refs/requested_policy; native commitment registry/recovery missing |
| F019 | feedback_type vs feedback_kind | SEMANTIC_CONFLICT | Keep evaluator enum + optional feedback_kind mapping documented; semantics need lifecycle validation |
| F020 | feedback accounting/revision | COMPATIBLE_EXTENSION | Retain counts/IDs/hashes; add revision record/policy outcome; R12 conflict keeps old commitment; no recovery integration |

## Query (F021–F024)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F021 | mode evaluation vs examination/practice | SEMANTIC_CONFLICT | Require evaluator `mode=evaluation` for sealed exam; add query_kind; practice only outside sealed evaluation; no enforced read-only flag |
| F022 | text/context_refs vs controlled query fields | COMPATIBLE_EXTENSION | Keep raw `text`+`context_refs`; add query_kind/optional tokens/structure/claim/evidence_refs; raw-English native front-end unsupported; free-text leakage procedural |
| F023 | query response_text/read-only hashes | MISSING_PROTOCOL_FIELD | Add actual conditional requirement response_text iff accepted/answer; state hash equality + read_only_confirmed lifecycle-checked; schema alone insufficient |
| F024 | outcome statuses insufficiency/contradiction/resource/execution/protocol | MISSING_PROTOCOL_FIELD | Extend joint statuses: abstain_insufficient_evidence, abstain_contradictory_evidence, unsupported, resource_exhausted, execution_failure, protocol_violation; map evaluator 4-value projection |

## Save / reload (F025–F028)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F025 | save payload/snapshot/components | SEMANTIC_CONFLICT | Keep evaluator empty save + response-generated snapshot_id; allow optional learner components/manifest; unified snapshot missing |
| F026 | save response identity/hashes | COMPATIBLE_EXTENSION | Require evaluator snapshot_id/hash/core/arm/session/seed; add state_hashes algorithm/protocol/cognitive/resource; canonical hash missing |
| F027 | reload payload snapshot/manifest/cold | COMPATIBLE_EXTENSION | Require snapshot_id; add optional manifest/components/verify_hashes/cold_process; identity mismatch fail-closed; unified reload missing |
| F028 | reload response identity_match/error | COMPATIBLE_EXTENSION | Require evaluator fields; map mismatch to protocol error/learner error; add state hashes; atomic multi-journal reload missing |

## Inspect (F029–F030)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F029 | inspect diagnostic_only/include/scope | SEMANTIC_CONFLICT | Keep evaluator allow-list enum; map learner scopes to allow-list; reject weights/gold/internals; diagnostic wrapper missing |
| F030 | inspect response unchanged/diagnostics | COMPATIBLE_EXTENSION | Retain diagnostic_only/state_hash_unchanged/diagnostics; add state_hashes; lifecycle verifies equality; implementation missing |

## Response envelope, statuses, accounting (F031–F040)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F031 | transport_status vs protocol_status | SEMANTIC_CONFLICT | Require both; lifecycle mapping ok↔completed etc; protocol layer implementation missing |
| F032 | learner_outcome vs cognitive_outcome | SEMANTIC_CONFLICT | Keep evaluator projection + canonical cognitive_outcome mapping; mapping validator missing |
| F033 | state hashes/algorithm/core hash | SEMANTIC_CONFLICT | Canonical `state_hashes` with algorithm; op-level state_hash/core_hash aliases cross-checked; canonicalization not implemented |
| F034 | consumed/offered/processed/rejected evidence | COMPATIBLE_EXTENSION | Item-level evidenceAccounting + evaluator counts/IDs; count/list consistency lifecycle check; adapter ledger missing |
| F035 | resource consumption | COMPATIBLE_EXTENSION | Add unified consumption (seconds canonical, wall_ms alias, HRL/candidate counts); meter missing |
| F036 | examination_mode/read_only flags | COMPATIBLE_EXTENSION | Require both evaluator flags and learner examination_mode; lifecycle hash equality; enforcement missing |
| F037 | uncertainty/evidence_need/evidence_refs | COMPATIBLE_EXTENSION | Require uncertainty and evidence_need on abstain/unsupported; native mapper missing |
| F038 | response_id/request_id echo | COMPATIBLE_EXTENSION | Require request_id echo + response_id/request_event_id; replay/echo check missing |
| F039 | baseline/experiment/learner/run/arm/session/seed echo | COMPATIBLE_EXTENSION | Require full identity echo and consistency; adapter context missing |
| F040 | diagnostics isolation | MISSING_PROTOCOL_FIELD | Allow-list/redaction; lifecycle disjoint from learner decisions; no inspect implementation |

## Constraints, lifecycle, native capabilities (F041–F060)

| ID | Field | Class | Proposed reconciliation / gap |
|---|---|---|---|
| F041 | additionalProperties/unknown fields | MATCH | Keep fail-closed unknown-field rejection |
| F042 | conditional answer/response_text enforcement | MISSING_PROTOCOL_FIELD | Add schema if/then + lifecycle attribution tests; evaluator currently prose-only |
| F043 | paired teaching annotation | SEMANTIC_CONFLICT | Keep paired_annotation rule; add joint stage/track/target; COGS→native mapping missing |
| F044 | evidence count consistency | MISSING_PROTOCOL_FIELD | Lifecycle arithmetic/list/id checks; native accounting missing |
| F045 | referential integrity | MISSING_PROTOCOL_FIELD | Adapter evidence registry per session/arm; reject unknown/cross-arm/gold refs |
| F046 | state-hash equality read-only | MISSING_PROTOCOL_FIELD | Independent lifecycle check before/after; schema const alone insufficient |
| F047 | session/arm isolation | SEMANTIC_CONFLICT | Namespace isolation keyed all IDs; cross-arm leak reject; isolation manager missing |
| F048 | replay_request_id | MISSING_LEARNER_CAPABILITY | Adapter seen-request ledger; not native cognition |
| F049 | snapshot identity | MISSING_LEARNER_CAPABILITY | Fail-closed identity manifest; atomic snapshot manager missing |
| F050 | semantic leakage/free-text gold | MISSING_PROTOCOL_FIELD | Gold fields syntactically forbidden; procedural review/tripwire still required; schema ≠ semantic isolation proof |
| F051 | protocol violation/execution/resource statuses | MISSING_PROTOCOL_FIELD | Add explicit protocol/cognitive statuses and evaluator projection; adapter mapping missing |
| F052 | raw-English query/teaching interpretation | MISSING_LEARNER_CAPABILITY | Keep raw English unsupported/abstain; no parser/hidden annotation as native cognition; future English front-end required |
| F053 | commitment-linked feedback/reconsideration | MISSING_LEARNER_CAPABILITY | Add fields; map responsibilities to R12/090R1/090R4 references; no unified recovery; R12 conflict keeps commitment |
| F054 | state isolation/atomic save/reload | MISSING_LEARNER_CAPABILITY | Per-component journals exist; unified manifest/state hash/isolation manager missing |
| F055 | HRL/Frontier/evidence access | COMPATIBLE_EXTENSION | Joint contract must preserve HRL/evidence access despite language failure; frozen checkpoints; adapter integration/call accounting missing |
| F056 | state hash canonicalization/core hash | SEMANTIC_CONFLICT | Agree canonical algorithm/content; evaluator mock core_hash_for is test-only placeholder; implementation/test needed |
| F057 | offered/processed/consumed/rejected/used accounting | MISSING_PROTOCOL_FIELD | Item-level evidence accounting with reasons; repeated/duplicates/contradictions/unsupported tags; adapter ledger missing |
| F058 | surface/annotation/world evidence distinction | MATCH | Preserve evidence_type/origin + track/kind/scope; annotations always supplied supervision, not grounding |
| F059 | Arms A/B/C/D and fairness axes | COMPATIBLE_EXTENSION | Bind arm config; separate order/evidence/supervision/prerequisite/exposure/resource axes; COGS 280 is supervised form–meaning, not L→W→P→C→S/grounding/prerequisite-verified shuffle; scheduler missing |
| F060 | minimal native conformance lifecycle/negative controls | UNRESOLVED | Define 15-step plan + negative controls; Tier-3 learner-integrity SKIPPED; no native conformance claim before implementation |

## Key incompatibilities requiring explicit joint decision

1. Version/naming: two draft protocol identities; new joint version needed (F002).
2. `request_id`/`event_id`, `op`/`operation`, session/experiment/learner/run identity
   and arm identity (F003–F006).
3. Budget field sets and wall time units (F008).
4. Baseline/core hash identity representation (F009, F033, F056).
5. Text-only `observe` vs native before/after/tokens world states (F016).
6. Feedback target evidence vs commitment-linked feedback (F018–F020).
7. Query mode/text vs controlled tokens/structure and raw-English unsupported
   capability (F021–F022, F052).
8. Save snapshot generation vs learner manifest/components; inspect allow-list
   vs learner scopes (F025, F029).
9. Transport/protocol/learner/cognitive status taxonomy and explicit
   insufficiency/contradiction/resource/protocol-violation semantics (F024,
   F031–F032, F051).
10. State hash canonicalization, read-only equality, isolation and manifest
    validation are lifecycle checks, not JSON Schema proofs (F023, F045–F046,
    F049–F050).
