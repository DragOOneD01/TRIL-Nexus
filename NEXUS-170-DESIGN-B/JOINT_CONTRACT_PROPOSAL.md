# NEXUS-170-DESIGN-B — Joint Educational Contract Proposal v0.2 (PROPOSAL PENDING JOINT APPROVAL)

**Status:** `JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW` · DESIGN ONLY ·
`joint_approval=PENDING` · `native_conformance=NOT_RUN` ·
`cognitive_evaluation=NOT_RUN` · `promotion=NONE`. Neither existing draft is
authoritative; this is a reconciliation candidate, not an accepted API.

## 1. Joint wire identity and canonical envelope

Machine-readable candidate schema:
`schemas/joint_contract.v0_2.proposal.schema.json` (Draft 2020-12).
Reconciled envelope principles:

- **Protocol/version:** `protocol='tril-nexus-educational-contract'`,
  `version='0.2-proposed-joint'`,
  `schema_version='tril-educational-interface/0.2-proposed-joint'`.
  Old `0.1-draft` / `0.2-proposed` are not mixed; migration requires joint
  approval.
- **Operation:** canonical wire field `op` (eight operations); optional
  `operation` alias must equal `op`.
- **Event/request identity:** canonical `request_id` uuid4; optional `event_id`
  alias must equal it; response echoes `request_id` and carries `response_id`.
- **Identity tuple:** evaluator `session_id`, `arm_id` plus learner
  `experiment_id`, `learner_id`, `run_id`, all required/echoed; per-session/arm
  isolation is a lifecycle requirement.
- **Seed:** integer >=0; identity echoed/validated on reset/save/reload and
  paired-seed runs.
- **Budgets:** evaluator budget fields retained (item counts, query chars,
  wall seconds); learner resource fields added (`max_steps`, `max_hrl_calls`,
  `max_candidate_evaluations`, `max_evidence_items`, `max_wall_ms` alias);
  seconds are canonical, lifecycle must reconcile wall units.
- **Architecture baseline:** `architecture_baseline` object with `identifier`,
  `core_hash`, `core_hashes`, optional frozen refs; reset retains evaluator
  `baseline_ref` and `expected_core_hash`; lifecycle requires equality with the
  baseline object and actual frozen hashes.
- **Payload:** operation-specific, `additionalProperties:false`, unknown fields
  rejected; field aliases only where explicitly listed and lifecycle-checked.

## 2. Reconciled operations

- **reset:** evaluator `baseline_ref`, `expected_core_hash`,
  `isolation{scope:'arm_session',fresh_memory:true}` retained; learner
  `declared_initial_baselines`, `preserve_frozen_artifacts` added. Fresh
  reset is canonical; declared-baseline restore requires manifest approval.
- **teach:** evaluator `items[evidence_id,type,origin,observable,annotation]`
  retained with paired-annotation constraint and supplied-supervision label;
  joint adds required `curriculum_track`, per-item `stage`, `observed_form`,
  `target`, `evidence_refs`; `examples` is an optional alias with equality
  validation. Supplied annotations never count as grounded/native acquisition.
- **observe:** evaluator identity/type/origin retained; joint supports
  `observation_mode='world_state'` with `tokens`, `before`, `after` for native
  R12 discovery, or `observation_mode='surface_text'` with `text` (explicitly
  unsupported/abstain for native R12 unless a future approved language
  interface exists). Text must not be silently converted into hidden
  structured state.
- **feedback:** evaluator `feedback_id`, `target_evidence_id`,
  `feedback_type`, `note` retained; joint adds `target_commitment_id`,
  `previous_event_id`, `commitment_ref`, `public_evidence_refs`,
  `public_observation`, `requested_policy`, optional `feedback_kind` with
  explicit mapping. No hidden tutor repair/hypothesis.
- **query:** evaluator `mode='evaluation'`, `text`, `context_refs` retained;
  joint adds `query_kind` (`raw_english_examination`, `controlled_tokens`,
  `structure_claim`, `equivalence`), optional structured native query fields
  (`tokens`, `tokens_a/b`, `structure`, `claim`,
  `legitimately_available_context`, `evidence_refs`). Raw English remains
  honestly unsupported/abstain; controlled structured queries are native.
- **save:** evaluator save request may be empty and response supplies
  `snapshot_id`; joint adds optional learner components/manifest/description;
  response includes evaluator identity fields plus canonical state hashes/
  protocol/cognitive/resource data.
- **reload:** evaluator `snapshot_id` required; joint adds optional manifest,
  `verify_hashes`, `cold_process`, components; identity mismatch (session,
  arm, seed, core) must fail closed, never silently partial restore.
- **inspect:** evaluator `diagnostic_only:true` and allow-list `include` enum
  retained; learner scopes map to allow-list; diagnostic-only, non-mutating,
  no weights/gold/evaluator scoring fields; never a learner decision input.

## 3. Response and statuses

Joint response contains BOTH evaluator compatibility fields
(`transport_status`, `learner_outcome`) and canonical learner fields
(`protocol_status`, `cognitive_outcome`) with explicit lifecycle mappings:

- `transport_status`: `ok` / `transport_error`.
- `protocol_status`: `completed`, `rejected_invalid_request`,
  `protocol_violation`, `execution_failure`, `resource_exhausted`,
  `unsupported_operation`, `error`.
- `learner_outcome` projection: `accepted`, `abstain`, `unsupported`, `error`.
- `cognitive_outcome.status`: `answer`,
  `abstain_insufficient_evidence`, `abstain_contradictory_evidence`, `abstain`,
  `unsupported`, `resource_exhausted`, `execution_failure`, `conflict`,
  `acquired`, `consistent`, `retracted`, `reset`, `saved`, `reloaded`,
  `inspected`, `unknown` — with answer/evidence_need/evidence_refs/uncertainty/
  revision and explicit conditional requirements.
- `state_hashes {algorithm,before,after}` canonical; evaluator op-level
  `state_hash`/`state_hash_before`/`state_hash_after` retained as projections
  validated equal; `core_hash` validated against baseline; read-only
  query/inspect require before == after.
- Evidence accounting requires offered/processed/consumed/rejected counts and
  item-level refs with reasons; duplicate/repeat/contradiction/unsupported
  evidence are explicit.

## 4. Lifecycle vs schema

JSON Schema enforces structure/field names and some conditionals only. The
following are **lifecycle/evaluator controls**, not schema proofs: count/list
consistency, referential integrity of evidence/context IDs, session/arm
isolation, replay rejection, snapshot identity, state-hash equality, free-text
semantic leakage, diagnostic separation, and read-only enforcement. Schema
validation is NOT semantic-isolation evidence.

## 5. Native responsibility boundary

The interface/adapter translates representations and manages lifecycle; it
does not generate hypotheses, target roles, corrective interpretations or
cognitive decisions. HRL/Frontier remains the backbone; existing validated
L/W/P/C/S/R12 components are reused; raw English remains unsupported until a
future approved language interface. See `COGNITIVE_RESPONSIBILITY_MATRIX.md`.
