# NEXUS-170-DESIGN-B-R2R2-R1 — Joint Educational Contract Specification (M1 Joint Contract Freeze Candidate, Corrective Release)

**Status:** `M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL` only after
owner-run validation; as authored validation `NOT_RUN`. **DESIGN ONLY.**
`execution_scope=DESIGN_ONLY` · `joint_approval=PENDING` ·
`native_adapter_authorization=NOT_GRANTED` ·
`native_adapter_implementation=NOT_STARTED` · `native_inference=NOT_RUN` ·
`training=NOT_RUN` · `independent_cognitive_evaluation=NOT_RUN` ·
`historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.

This is the single authoritative R2R2-R1 contract candidate (corrective release
of R2R2; clarification semantics unchanged, local LFS pointer verifier fixed
and metadata/schema `$id` versioned). It is a narrowly
scoped clarification revision of published R2R1 revision
`30bd65984748d0dbd0ba7994a14a82b016361689` resolving four freeze clarification
groups: historical tree digest/Git provenance (`HISTORICAL_TREE_DIGEST_SPEC.md`),
resource-budget units/accounting (`RESOURCE_BUDGET_CONTRACT.md`), canonical
numeric-domain closure (`CANONICAL_NUMERIC_CLOSURE_REPORT.md`) and cognitive
content identity across sessions (`COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`);
see `JOINT_FREEZE_CLARIFICATIONS.md`. It reconciles
`NEXUS-170-DESIGN-B-R1R1`, René's pinned Phase 15/16 review bundle at commit
`61600d13970f1a258b73cf48118cec0fc0baf053`, René's Phase17 findings and the
verified NEXUS-168/169 current learner baseline retained unchanged from R2R1.
Nothing here is jointly approved; all `PROPOSED_RESOLUTION` and
`REQUIRES_JOINT_APPROVAL` items remain pending. René's acceptance of R2 at
`9b74b619…` is not approval of every R2R1/R2R2/R2R2-R1 change. Older `0.3`/`0.1`
drafts are not silently accepted.

## 1. Contract version, profile and capability declarations

- `protocol = "tril-nexus-educational-contract"`
- `version = "0.4-proposed-joint-m1"` **retained from R2** (no wire
  incompatibility introduced by R2R1/R2R2-R1 corrections; schema metadata `$id`
  paths updated to the R2R2-R1 package namespace)
- `schema_version = "tril-educational-interface/0.4-proposed-joint-m1"`
- `m1_profile = "m1-candidate-r2"` (required on every request/response
  envelope; other values rejected structurally and runtime negotiation errors
  use `protocol_status="profile_not_supported"`, `learner_outcome="error"`,
  `cognitive_outcome.status="unknown"`).
- **Negotiation/rejection:** one M1 candidate profile; no silent fallback to
  `0.1-draft`/`0.3-*`; incompatible peers rejected; no lossless claim for old
  envelopes. Test-only mechanical R1R1→R2/R2R1 migrated counterparts are
  explicit; no implicit runtime legacy adapter.
- **Capability declaration:** required in `resetResponsePayload`:
  `capability_declaration {profile, operations{reset,teach,observe,feedback,
  query,save,reload,inspect -> supported|partial|unsupported},
  raw_language_exam, autonomous_reconsideration}`. Declaration is an adapter
  claim, not proof; current proposed M1 scope declares `raw_language_exam=
  "unsupported"` and `autonomous_reconsideration="unsupported"`, feedback and
  query `partial`, other ops supported once an approved adapter exists.
- **Status dimensions:** malformed request → `protocol_status=
  "rejected_invalid_request"`, learner error, cognitive `unknown`; wrong
  profile → `profile_not_supported`; protocol-layer unsupported operation →
  `unsupported_operation`; protocol violation → `protocol_violation`;
  native capability absent → `transport_status="ok"`, `protocol_status=
  "completed"`, `learner_outcome="unsupported"`, cognitive `unsupported` with
  nonempty `evidence_need`; execution/resource failure → `execution_failure`/
  `resource_exhausted`; malformed item evidence → item-level rejected accounting,
  not protocol error.

## 2. Request and response envelopes

Machine-readable entry points: `schemas/request_envelope.schema.json`,
`schemas/response_envelope.schema.json` (root `$ref` to `common.defs.json`),
and `schemas/ops/<op>.payload.schema.json` for eight operations.

**Request required fields:** `protocol`, `version`, `schema_version`,
`m1_profile`, `op` (reset|teach|observe|feedback|query|save|reload|inspect),
`request_id` (UUIDv4 transport attempt), `event_id` (`evt-*` educational event),
`session_id`, `arm_id`, `experiment_id`, `learner_id`, `run_id`, `seed`,
`budgets`, `architecture_baseline`, `payload`. Optional:
`retry_of_request_id` (UUIDv4 retry linkage).

**Response required fields:** `protocol`, `version`, `schema_version`,
`m1_profile`, `response_id`, `request_id`, `event_id`, `op`,
`architecture_baseline`, `experiment_id`, `learner_id`, `run_id`, `session_id`,
`arm_id`, `seed`, `transport_status`, `protocol_status`, `learner_outcome`,
`cognitive_outcome`, `state_hashes`, `evidence_accounting`,
`resource_consumption`, `payload`. Optional: `protocol_detail`,
`examination_mode`, `replayed`, `request_content_sha256` (correlation digest
independently recomputed/verified by lifecycle). Schema shape alone cannot
verify equality/echo; lifecycle does.

**Error attribution:** `transport_status` (`ok|transport_error`),
`protocol_status` (`completed|rejected_invalid_request|profile_not_supported|
protocol_violation|execution_failure|resource_exhausted|unsupported_operation|
error`), `learner_outcome` (`accepted|abstain|unsupported|error`),
`cognitive_outcome.status` are separate; accepted ≠ independently correct; no
learner self-scoring/evaluator score field allowed.

## 3. Operations (payloads)

- **reset:** `baseline_ref`, `expected_core_hash`, `isolation{scope:
  "arm_session", fresh_memory:true}`, `declared_initial_baselines` for
  L/W/P/C/S/TIER4/R12; optional mode `fresh|from_declared_baseline`,
  `preserve_frozen_artifacts` only true. Response requires hashes, identities,
  `reset_confirmed:true`, `capability_declaration`.
- **teach:** `curriculum_track` (`supervised_form_meaning|situated_grounding`)
  and nonempty items; each requires `evidence_id,type,origin,observable,stage,
  curriculum_track,target`; `type="paired_annotation"` requires
  `annotation{supervision:"supplied_semantic_annotation",logical_form}`; other
  types forbid annotation. Supplied annotations are supervision only, never
  grounded knowledge.
- **observe:** nonempty observations; each requires `evidence_id,type,origin,
  observation_type`; `before_after_world_state` requires `tokens,before,after`;
  `single_world_state` requires `state`; `surface_text`/`demonstration` require
  `text`; no annotation property. `surface_text` preserved but native
  interpretation unsupported unless separately approved front-end; no hidden
  semantic conversion.
- **feedback:** nonempty feedbacks; each requires `feedback_id`, `target_type`,
  `feedback_type`. `evidence_only` requires `target_evidence_id` and forbids
  commitment/learner-response fields; `commitment` requires
  `target_commitment_id` and `previous_learner_response_id`. Optional typed
  public evidence/observation/explanatory material/note. **No
  `requested_policy`**, no tutor-directed retraction/recovery/
  accept-correction/forced-abstention fields. Feedback is evidence/challenge
  only; learner owns reconsideration.
- **query:** `oneOf` raw-language examination vs structured native probe. Raw:
  `query_kind="raw_language_examination"`, `mode="evaluation"`, `text`,
  optional public context refs; gold/LF/interpretation/target roles/reasoning
  graphs rejected structurally. Structured: `query_kind=
  "structured_native_probe"`, `probe_type` controlled_tokens/structure_claim/
  equivalence, `diagnostic_label="structured_diagnostic_evaluation"`,
  `mode="evaluation"`, probe-specific fields. Structured success never
  reported as raw-language comprehension.
- **save:** optional snapshot_id/components/journal_root_ref/description;
  response returns snapshot identity and hashes. M1 snapshot manifest uses
  frozen_component_manifest_sha256/mutable_state_manifest_sha256/
  event_ledger_sha256 (schema fields optional for compatibility; lifecycle
  requires complete manifest requirements for M1 save/reload candidates).
- **reload:** requires snapshot_id and full manifest (snapshot_id,
  experiment/learner/run/session/arm, seed, state_hash, core_hash,
  component_hashes, optional manifest hashes); optional cold_process/components.
  No `verify_hashes` bypass; identity mismatch/corrupt/incomplete manifest fails
  closed (`identity_match:false` forces error protocol/learner and unknown/
  execution_failure cognition; no partial restore; manifest completeness
  checked against independent expected inventory).
- **inspect:** requires `diagnostic_only:true` and allow-listed `include`;
  optional scope/include_hashes/component; response requires
  `state_hash_unchanged:true` and diagnostics. Diagnostic-only, non-mutating,
  outside learner decision inputs; weights/gold/scoring rejected.

## 4. Identity and replay

See `IDENTITY_AND_REPLAY_CONTRACT.md` and
`COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`. Transport `request_id` ≠ educational
`event_id`; complete identity tuple (experiment, learner, run, session, arm,
seed) enforced by strict reference checker; event idempotency keyed by
(event_id, identity tuple) + event/evidence digest in durable admin ledger;
identical retry never executes twice; conflicting duplicate/evidence conflict/
cross-learner/arm/experiment/run/seed fail closed; unauthorized session change
rejected; verified cold-reload continuation record binds ownership scope,
old/new session, snapshot identity and content/core/manifest digests; replay
protection survives save/cold reload; correlation verified; no exactly-once
claim without durable transaction/recovery implementation. **R2R2 content
identity:** persistent cognitive-content digest `tril-state-v1` includes only
content (state schema version + knowledge/commitments/evidence associations/
persistent journals), excludes ownership tuple/session/snapshot/admin/
evaluator/transient; ownership scope and session/snapshot/continuation bindings
are independently verified so identical content hash alone never authorizes
cross-learner/arm/run/experiment/seed restoration and unchanged content retains
its digest across authorized session change (D01–D12).

## 5. State categories, frozen components, administrative state

See `LIFECYCLE_INTEGRITY_CONTRACT.md` and
`SNAPSHOT_MANIFEST_REQUIREMENTS.json`. Persistent cognitive state
(`tril-state-v1`), administrative protocol state (`tril-admin-state-v1` /
`event_ledger_sha256`), frozen components (`tril-manifest-v1`), mutable state
manifest (`tril-mutable-state-v1`), full snapshot manifest
(`tril-snapshot-manifest-v1`), evaluator-owned state (custody separate) and
transient cognition (excluded) are distinct. Administrative state may change
for examination bookkeeping without changing persistent cognitive knowledge;
it must never become educational evidence. Snapshot acceptance requires
complete independent expected inventory, unique normalized paths, no
traversal/symlink, exact raw byte hashes, manifest digest, learner/frozen
identity, admin ledger digest, component hashes, persistent state hash, correct
sub-manifest digests and no evaluator artifacts; invalid snapshots rejected
before any restoration; no partial restore. Schema validation is explicitly
separate from lifecycle validation (schema-valid wrong state hash/other-learner
identity/incomplete manifest rejected by lifecycle; legacy L05/L06 + M01–M19).

## 6. Canonical serialization and hashing

See `CANONICAL_SERIALIZATION_SPEC.md`, historical
`CANONICALIZATION_VECTORS.json` V01–V28 and R2R2 closure
`CANONICALIZATION_VECTORS_R2R2.json` V29–V42. TRIL-CJ-1 is a restricted
RFC 8785 profile corrected in R2R1 (decimal/exponent thresholds, `0.000001`
decimal, `1e-7` exponent, `1e21`→`1e+21`, `-0.0`→`0`, safe integers, lone
surrogate rejection, duplicate keys, UTF-16 key order, no normalization, UTF-8,
domain-separated SHA-256, raw artifact bytes separate; V01–V12 preserved +
V13–V28) and clarified in R2R2 for numeric-domain closure: any value whose
canonical text is a bare decimal integer outside safe range (`1e20`, `-1e20`,
`9007199254740992.0`) is rejected `unsafe_integer`, so admitted canonical
output always reparses/recanonicalizes identically; historical V17 preserved as
historical evidence and V29 is its versioned rejection counterpart; narrowing
requires joint approval. State algorithm `tril-cj1-sha256-v1`; native formats
not rewritten; canonical profile requires joint approval.

## 7. Evidence accounting, resource budgets, autonomy and examination isolation

See `EVIDENCE_ACCOUNTING_CONTRACT.md`, `RESOURCE_BUDGET_CONTRACT.md`,
`LEARNER_EPISTEMIC_AUTONOMY.md` (byte-identical to R1R1) and
`EXAMINATION_ISOLATION_CONTRACT.md`. Evidence item-level
offered/processed/consumed/rejected accounting, set relations, counter
reconciliation, retry/cold-reload no double count, provenance categories, and
admin records excluded from educational evidence. Resource budgets: all
existing fields have explicit units/measurement/enforcement/scope/accumulation/
reset/exhaustion/measurability; per-request transport, per-educational-event
cognitive, cumulative session/arm, startup/cold-reload and steady-state costs
distinct; idempotent retry does not duplicate exposure/cognitive execution
while real transport/admin cost is recorded; unavailable metrics reported
explicitly `UNAVAILABLE` (never fabricated zero); exhaustion distinct from
cognitive incorrectness/unsupported/abstain/protocol/execution failure (R01–R13;
optional additive schema accounting fields/`UNAVAILABLE` metric values require
joint approval). Learner epistemic autonomy preserved: educator supplies
information/instruction/observations/demonstrations/feedback; learner owns
forming/evaluating/revising/justifying conclusions via native mechanisms and
evidence; no tutor-directed recovery/forced conclusions; HRL/Frontier remains
cognitive backbone; no linguistic veto. Raw-language vs structured diagnostic
separate; no persistent cognitive mutation during examination; transient
reasoning allowed; admin records allowed/accounted; evaluator custody/access
separation; no sealed items accessed/generated; autonomous reconsideration
unsupported and manual retraction not autonomous revision.

## 8. Current learner baseline, minimal M1 scope, validation

`CURRENT_LEARNER_BASELINE.json`/`.md` establishes exact NEXUS-168/169 components
L, W, P, C, S, R11 Tier-4, R12/R12R1 and actual HRL/Frontier invocation, and
concludes **no single existing native learner entry point exposes all eight
operations**. `NATIVE_INTEGRATION_BOUNDARIES.md` separates actual native
boundaries from allowed future adapter integration/routing/lifecycle/
accounting responsibilities and forbidden cognition/parsing/tutor-directed
actions. `NATIVE_OPERATION_MAPPING.json`/`.md` maps all eight operations to
exact native source paths/callables/signatures/dependencies/output/evidence/
gaps/acceptance. `M1_IMPLEMENTATION_SCOPE.md` and `M1_ACCEPTANCE_PLAN.md`
define bounded M1 scope and Tier 1–5 validation. Tier 4 native integration and
Tier 5 independent cognitive evaluation are `NOT_RUN`; design validation is
not capability promotion. Final candidate status only after all design checks
pass:
`M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`.
