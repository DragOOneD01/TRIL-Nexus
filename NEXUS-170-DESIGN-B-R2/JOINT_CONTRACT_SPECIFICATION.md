# NEXUS-170-DESIGN-B-R2 — Joint Educational Contract Specification (M1 Finalization Candidate)

**Status:** `M1_JOINT_CONTRACT_FINALIZATION_CANDIDATE_READY_FOR_REVIEW` (only
after owner-run validation; as authored `VALIDATION_PENDING`). **DESIGN ONLY.**
`execution_scope=DESIGN_ONLY` · `joint_approval=PENDING` ·
`native_adapter_implementation=NOT_STARTED` · `native_inference=NOT_RUN` ·
`training=NOT_RUN` · `independent_cognitive_evaluation=NOT_RUN` ·
`historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.

This is the single authoritative R2 contract candidate. It reconciles
`NEXUS-170-DESIGN-B-R1R1` (learner-side), René's pinned Phase 15/16 review
bundle at commit `61600d13970f1a258b73cf48118cec0fc0baf053`, and René's
proposed M1 defaults. Nothing here is jointly approved; all `PROPOSED_RESOLUTION`
and `REQUIRES_JOINT_APPROVAL` items remain pending. Older evaluator
`0.3-joint-proposed` proposals are superseded by R1R1 `0.3-proposed-joint-r1`
and this R2 `0.4-proposed-joint-m1` candidate; no older proposal is silently
adopted.

## 1. Contract version, profile and capability declarations

- `protocol = "tril-nexus-educational-contract"`
- `version = "0.4-proposed-joint-m1"`
- `schema_version = "tril-educational-interface/0.4-proposed-joint-m1"`
- `m1_profile = "m1-candidate-r2"` (required on every request/response
  envelope; any other value is rejected structurally and runtime profile
  negotiation errors use `protocol_status="profile_not_supported"` with
  `learner_outcome="error"` and `cognitive_outcome.status="unknown"`).
- **Negotiation / rejection:** R2 defines a single M1 candidate profile; there
  is no silent fallback to `0.1-draft` or `0.3-*`. A peer speaking another
  profile/version is rejected (schema const mismatch or explicit
  `profile_not_supported` protocol response). No lossless claim is made for
  old envelopes; `R1R1_TO_R2_CHANGELOG.md` and the explicit test-only migration
  helper document mechanical counterparts.
- **Capability declaration:** required in `resetResponsePayload`:
  `capability_declaration {profile, operations{reset,teach,observe,feedback,
  query,save,reload,inspect -> supported|partial|unsupported},
  raw_language_exam, autonomous_reconsideration}`. Declaration is an explicit
  adapter/implementation claim, not proof of capability; current proposed M1
  scope declares `raw_language_exam="unsupported"` and
  `autonomous_reconsideration="unsupported"`, feedback and query `partial`,
  with the other operations supported once an approved adapter exists.
- **Unsupported native behavior vs malformed request vs protocol failure vs
  cognitive failure:** distinct dimensions:
  - malformed request → `protocol_status="rejected_invalid_request"`,
    `learner_outcome="error"`, cognitive `unknown`;
  - wrong profile → `protocol_status="profile_not_supported"` (same error
    projection);
  - protocol-layer unsupported operation → `protocol_status=
    "unsupported_operation"` (same error projection);
  - protocol violation → `protocol_status="protocol_violation"`, error/unknown;
  - native capability absent/unsupported → `transport_status="ok"`,
    `protocol_status="completed"`, `learner_outcome="unsupported"`,
    `cognitive_outcome.status="unsupported"` with nonempty `evidence_need`;
  - execution/resource failure → `protocol_status="execution_failure"` or
    `"resource_exhausted"`, learner error, cognitive `execution_failure`/
    `resource_exhausted`;
  - malformed/invalid evidence within a valid request → item-level rejected
    accounting, not a protocol error.

## 2. Request and response envelopes

Machine-readable entry points: `schemas/request_envelope.schema.json`,
`schemas/response_envelope.schema.json` (root `$ref` to `common.defs.json`),
and `schemas/ops/<op>.payload.schema.json` for the eight operations.

**Request envelope required fields:** `protocol`, `version`, `schema_version`,
`m1_profile`, `op` (reset|teach|observe|feedback|query|save|reload|inspect),
`request_id` (UUIDv4 transport attempt), `event_id` (`evt-*` educational event),
`session_id`, `arm_id`, `experiment_id`, `learner_id`, `run_id`, `seed`,
`budgets`, `architecture_baseline`, `payload`. Optional: `retry_of_request_id`
(UUIDv4; explicit retry linkage).

**Response envelope required fields:** `protocol`, `version`, `schema_version`,
`m1_profile`, `response_id`, `request_id`, `event_id`, `op`,
`architecture_baseline`, `experiment_id`, `learner_id`, `run_id`,
`session_id`, `arm_id`, `seed`, `transport_status`, `protocol_status`,
`learner_outcome`, `cognitive_outcome`, `state_hashes`,
`evidence_accounting`, `resource_consumption`, `payload`. Optional:
`protocol_detail`, `examination_mode`, `replayed`, `request_content_sha256`
(correlation digest, if supplied must be recomputed/verified by lifecycle).
Response envelopes echo `request_id` and `event_id`; correlation is
independently verifiable by matching the request and response identities and,
when present, `request_content_sha256` = `tril-request-v1` canonical digest of
the request envelope bytes. Schema shape alone cannot verify equality/echo;
lifecycle does.

**Error attribution:** `transport_status` (`ok|transport_error`),
`protocol_status` (`completed|rejected_invalid_request|profile_not_supported|
protocol_violation|execution_failure|resource_exhausted|unsupported_operation|
error`), `learner_outcome` (`accepted|abstain|unsupported|error`), and
`cognitive_outcome.status` are separate dimensions. `learner_outcome` is a
derived projection; accepted ≠ independently correct. No learner
self-scoring/evaluator score field is allowed. Protocol acceptance does not
equal cognitive correctness.

## 3. Operations (payloads)

- **reset:** `baseline_ref`, `expected_core_hash`, `isolation{scope:
  "arm_session", fresh_memory:true}`, `declared_initial_baselines` for
  L/W/P/C/S/TIER4/R12; optional mode `fresh|from_declared_baseline`,
  `preserve_frozen_artifacts` may only be true. Response requires hashes,
  identities, `reset_confirmed:true`, and `capability_declaration`.
- **teach:** `curriculum_track` (`supervised_form_meaning|situated_grounding`)
  and nonempty `items`; each item requires `evidence_id,type,origin,observable,
  stage,curriculum_track,target`; `type="paired_annotation"` requires
  `annotation{supervision:"supplied_semantic_annotation",logical_form}`; other
  types forbid annotation. Supplied annotations are supervision only, never
  grounded knowledge.
- **observe:** nonempty `observations`; each requires `evidence_id,type,origin,
  observation_type`; `before_after_world_state` requires `tokens,before,after`;
  `single_world_state` requires `state`; `surface_text`/`demonstration` require
  `text`; no annotation property is permitted. `surface_text` is structurally
  preserved but native interpretation is unsupported unless separately approved
  representation/front-end exists; no hidden semantic conversion.
- **feedback:** nonempty `feedbacks`; each requires `feedback_id`,
  `target_type`, `feedback_type`. `evidence_only` requires
  `target_evidence_id` and forbids commitment/learner-response target fields;
  `commitment` requires `target_commitment_id` and
  `previous_learner_response_id`. Optional typed public evidence refs,
  public observation, explanatory material, note. **No `requested_policy`** and
  no tutor-directed retraction/recovery/accept-correction/forced-abstention
  fields. Feedback is evidence/challenge only; learner owns reconsideration.
- **query:** `oneOf` mutually exclusive raw-language examination vs structured
  native probe. Raw: `query_kind="raw_language_examination"`, `mode=
  "evaluation"`, `text`, optional public context refs; gold/LF/interpretation/
  target roles/reasoning graphs rejected structurally. Structured:
  `query_kind="structured_native_probe"`, `probe_type` controlled_tokens/
  structure_claim/equivalence, `diagnostic_label=
  "structured_diagnostic_evaluation"`, `mode="evaluation"`, probe-specific
  fields. Structured success must never be reported as raw-language
  comprehension; metrics/denominators separate.
- **save:** optional `snapshot_id`, `components`, `journal_root_ref`,
  `description`; response returns snapshot identity and hashes. R2 M1 manifest
  additionally requires/uses `frozen_component_manifest_sha256`,
  `mutable_state_manifest_sha256`, `event_ledger_sha256` on reload manifest
  (schema fields optional for structural compatibility; lifecycle requires them
  for M1 save/reload candidates).
- **reload:** requires `snapshot_id` and full `manifest` (snapshot_id,
  experiment/learner/run/session/arm, seed, state_hash, core_hash,
  component_hashes, optional R2 manifest hashes); optional `cold_process`,
  `components`. No `verify_hashes` bypass exists; identity mismatch or corrupt
  hash fails closed (`identity_match:false` forces error protocol/learner and
  unknown/execution_failure cognition; no partial restore).
- **inspect:** requires `diagnostic_only:true` and allow-listed `include`;
  optional `scope`, `include_hashes`, `component`; response requires
  `state_hash_unchanged:true` and diagnostics. Diagnostic-only, non-mutating,
  outside learner decision inputs; weights/gold/scoring rejected.

## 4. Identity and replay

Full identity scope, stable/cold-reload fields, event idempotency, replay
protection and crash/retry semantics are specified in
`IDENTITY_AND_REPLAY_CONTRACT.md`. Summary: transport `request_id` ≠
educational `event_id`; event idempotency is keyed by (event_id, identity
tuple) plus event payload digest in durable ledger; identical retry never
executes twice; conflicting duplicate event digest fails closed; cross-learner
and cross-arm replay rejected; correlation independently verified; replay
protection survives save/cold reload via persisted event-ledger state; no
exactly-once claim without durable transaction/recovery guarantees.

## 5. Frozen components, mutable state, transient cognition

See `LIFECYCLE_INTEGRITY_CONTRACT.md`. Frozen mechanisms/checkpoints and
immutable experimental configuration have separate identity/manifests from
mutable persistent learner state (acquired knowledge, learner commitments,
evidence associations, journals, deduplication state). Transient cognition
(working hypotheses, temporary structures, intermediate computations,
temporary investigation plans) is permitted during examination/read-only
operation and excluded from persistent-state digests. Evaluator audit logs are
custody/audit artifacts, never learner knowledge or examination answer source.
Schema validation is explicitly separated from runtime lifecycle validation:
schema-valid wrong state hashes or other-learner identities must be rejected
by lifecycle identity/hash checks (synthetic reference cases L01–L11).

## 6. Canonical serialization and hashing

See `CANONICAL_SERIALIZATION_SPEC.md` and `CANONICALIZATION_VECTORS.json`.
TRIL-CJ-1 is a restricted RFC 8785 profile; state manifest hashing is
domain-separated SHA-256 over canonical JSON; raw artifact/checkpoint/journal
bytes are hashed as exact bytes, not canonicalized; native formats are not
rewritten for canonicalization. `state_hashes.algorithm="tril-cj1-sha256-v1"`.
Canonical profile requires joint approval (`REQUIRES_JOINT_APPROVAL`).

## 7. Evidence accounting, autonomy and examination isolation

Item-level offered/processed/consumed/rejected accounting, set relations,
counter derivation, retry/duplicate/cold-reload no-double-count rules and
budget units are in `EVIDENCE_ACCOUNTING_CONTRACT.md`. Supervised
annotations/observable evidence/educator statements/learner hypotheses/
learner conclusions/evaluator judgments are distinct. Learner epistemic
autonomy is preserved unchanged from R1R1 (`LEARNER_EPISTEMIC_AUTONOMY.md`);
evaluation categories (justified revision, justified disagreement,
unjustified acceptance, unjustified persistence, appropriate abstention,
unsupported native behavior) are defined; current autonomous reconsideration
is unsupported, manual retraction is not autonomous revision, M1 exposes
unsupported behavior rather than simulating it. Examination isolation is in
`EXAMINATION_ISOLATION_CONTRACT.md`: no persistent state mutation during
examination, transient native reasoning allowed, raw vs structured
separation, evaluator custody/independence, no sealed items accessed/generated.

## 8. Minimal M1 native scope and validation

`M1_IMPLEMENTATION_SCOPE.md` maps all eight operations to exact native source
paths/callables/signatures/dependencies/outputs/evidence/adapter
responsibilities/gaps/acceptance; `NATIVE_OPERATION_MAPPING.json` is the
machine-readable mapping. Adapter work (routing, identity/integrity, exposing
native results) is separated from cognitive development; no new cognitive
capability is implemented. Raw-language queries and autonomous feedback remain
unsupported/partial where native mechanisms do not support them. Validation
methodology (Tiers 1–5) and acceptance plan are in `M1_ACCEPTANCE_PLAN.md`.
Tier 4 native integration and Tier 5 independent cognitive evaluation are
`NOT_RUN`; design validation is not capability promotion.
