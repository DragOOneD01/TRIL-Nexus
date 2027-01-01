# NEXUS-170-DESIGN-B-R2R2-R1 — Identity and Replay Contract

**Status:** `PROPOSED_RESOLUTION` / `REQUIRES_JOINT_APPROVAL`; DESIGN ONLY;
`joint_approval=PENDING`; `native_adapter_authorization=NOT_GRANTED`;
native adapter `NOT_STARTED`; `promotion=NONE`.
R2R1 corrected the R2 synthetic replay checker defect (R2 compared only learner
and arm identity; R2R1 enforces complete identity scope). R2R2 Clarification D
separates **persistent cognitive-content identity** (`tril-state-v1`, content
only) from ownership/experimental scope, transport session identity,
snapshot/lifecycle transaction identity and administrative continuation
identity; full identity verification and replay protection remain mandatory.
See `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`.

## 1. Complete identity scope and separation

| Identity | Scope / meaning | Format in schema | Stable across cold reload? |
|---|---|---|---|
| `experiment_id` | experimental campaign/curriculum study | nonempty string | **yes**; any change is unauthorized replay (`cross_experiment_replay`) |
| `learner_id` | learner identity / state owner | nonempty string | **yes**; any change is cross-learner replay (`cross_learner_replay`) |
| `run_id` | experimental run identity | nonempty string | **yes**; any change is cross-run replay (`cross_run_replay`) |
| `seed` | paired-seed/experimental seed | integer >=0 | **yes**; any change is cross-seed replay (`cross_seed_replay`) |
| `arm_id` | experimental arm (A/B/C/D/ablation) | `arm-*` pattern | **yes**; any change is cross-arm replay (`cross_arm_replay`) |
| `session_id` | runtime/transport session namespace | `sess-*` pattern | **normally stable; may legitimately change only through a verified authorized cold-reload continuation**, never merely by changing a transport request or opening an unbound session |
| `request_id` | transport request attempt identity | UUIDv4 | **no**; each new transport attempt gets a new UUID; a retry may reference the prior request via optional `retry_of_request_id` |
| `event_id` | educational event identity | `evt-*` pattern | **yes** for the durable educational event; reused on retries; new educational event gets a new `event_id` |
| `evidence_id` | evidence item identity | `ev-*` pattern | **yes** within learner provenance/journal scope; same id with different content/provenance is a conflict |
| `feedback_id` | feedback event identity | `fb-*` pattern | **yes** in evidence ledger |
| `learner_response_id` | learner-produced response identity | `lresp-*` pattern | **yes** in commitment/evidence provenance |
| `commitment_id` | learner-generated cognitive commitment identity | `cmt-*` pattern | **yes** (never tutor-assigned) |
| `snapshot_id` | saved snapshot identity | `snap-*` pattern | **yes**; reload references exact snapshot |
| `response_id` | response message identity | `rsp-*` pattern | per response; not learner knowledge |
| `continuation_id` | authorized cold-reload continuation identity (administrative record, not message field) | nonempty `cont-*` record id | **yes** in durable admin state; binds old/new session to snapshot identity and digests |

**Transport vs educational identity:** `request_id` identifies one transport
attempt; `event_id` identifies the educational event. They are not aliases.
An identical educational event retry MUST reuse `event_id` and may use a new
`request_id` with optional `retry_of_request_id` referencing the prior
transport request. A new educational event requires a new `event_id`. A
single `request_id` cannot carry two different `event_id` values
(`request_event_conflict`); a supplied `retry_of_request_id` must match the
prior transport request (`invalid_retry_correlation`).

**Scope and isolation:** all references are scoped to the full identity tuple
(experiment, learner, run, session, arm, seed). Evidence/context/commitment
references must belong to the same tuple; cross-learner, cross-session,
cross-run, cross-seed, cross-arm and cross-experiment references are rejected.
For authorization/restoration the **ownership/experimental scope** is
`(experiment_id, learner_id, run_id, arm_id, seed)` and must be verified
independently from content hashes; transport `session_id` belongs to the
snapshot/lifecycle binding and admin continuation record, not to the persistent
cognitive-content digest. Identical cognitive content across learners/arms is
NOT sufficient to authorize restoration (D04/D05/D09–D11).

**Persistent cognitive-content identity:** `tril-state-v1` hashes only
persistent cognitive content (`state_schema_version` + acquired knowledge/
commitments/evidence associations/persistent journals); it excludes ownership/
experimental tuple, `session_id`, snapshot/continuation ids, admin/evaluator/
transient state. Consequently unchanged acquired knowledge keeps the same
cognitive-content digest across an authorized cold-reload session change (D01),
actual learning changes it (D02), admin bookkeeping does not (D03/D08), and
replay after authorized cold reload remains idempotent with no duplicate
mutation (D07).

## 2. Cold-reload continuation identity

A valid cold reload must not be rejected merely because a transport/runtime
session identity legitimately changes, and an unauthorized identity change
must not be accepted as a legitimate continuation. The contract therefore
separates them:

- **Authorized cold-reload continuation:** during verified cold reload of a
  valid snapshot (manifest completeness, identity tuple, frozen identity,
  state/admin/component hashes all verified before restoration), the adapter
  persists a continuation record in durable administrative state
  (`tril-admin-state-v1`). The record binds:
  `continuation_id`, `experiment_id`, `learner_id`, `run_id`, `arm_id`, `seed`,
  `old_session_id`, `new_session_id`, `snapshot_id`, **content digest
  `state_hash` (`tril-state-v1`)**, `core_hash`,
  `frozen_component_manifest_sha256`, `mutable_state_manifest_sha256`,
  `event_ledger_sha256`, and `verified_by_reload=true`; its identity digest
  uses domain `tril-continuation-v1`. The ownership scope, old/new session,
  snapshot identity and all content/core/frozen/admin digests are verified
  independently; a matching content hash alone is insufficient. The new
  session is then authorized for this learner and this snapshot only; old
  durable event ids remain deduplicated and new events in the new session are
  allowed. Unchanged cognitive content retains the same `tril-state-v1` digest
  across the session change.
- **Unauthorized session change:** a request with a new `session_id` and no
  valid continuation record fails closed (`unauthorized_session_change` and
  considered cross-session replay).
- **Invalid continuation identity:** a supplied continuation record whose
  identity tuple, old/new session, snapshot id, state/core/manifest digests or
  verified-reload binding do not match the saved snapshot/admin ledger fails
  closed (`invalid_continuation_identity`).
- New transport `request_id` alone does **not** authorize a new session;
  `session_id` is not a transport attempt field. Cross-session replay of an old
  event without a valid continuation is rejected.

## 3. Distinguishing replay, retry and continuation cases

The strict synthetic reference checker covers the following cases (original
R2 cases L01–L11 are preserved separately as immutable legacy regression):

| # | Case | Expected lifecycle result | Reason code / rule |
|---:|---|---|---|
| 1 | Same-session transport retry | accept idempotent replay; no additional mutation | `idempotent_replay_no_duplicate_mutation` |
| 2 | Same educational event retried with new request ID | accept idempotent replay; no additional mutation | `idempotent_replay_no_duplicate_mutation` (optional `retry_of_request_id` must match) |
| 3 | Authorized continuation after cold reload | accept authorized new session/event only through verified continuation | `authorized_cold_reload_continuation` |
| 4 | Unauthorized cross-session replay | reject fail closed | `unauthorized_session_change` |
| 5 | Cross-learner replay | reject fail closed; no state leakage | `cross_learner_replay` |
| 6 | Cross-arm replay | reject fail closed | `cross_arm_replay` |
| 7 | Cross-experiment replay | reject fail closed | `cross_experiment_replay` |
| 8 | Conflicting duplicate educational events | reject fail closed; never execute or overwrite ledger | `conflicting_duplicate_event` |
| — | Wrong run identity | reject fail closed | `cross_run_replay` |
| — | Wrong seed identity | reject fail closed | `cross_seed_replay` |
| — | Replay after cold reload | idempotent replay; no duplicate mutation | `replay_after_cold_reload_no_duplicate_mutation` |
| — | Duplicate event identity with different evidence | reject fail closed | `duplicate_event_identity_conflicting_evidence` |
| — | Invalid continuation identity | reject fail closed | `invalid_continuation_identity` |
| — | Same request ID with different event ID | reject correlation conflict | `request_event_conflict` |
| — | New event in same scope | accept as new educational event (regression control) | `new_educational_event` |

Synthetic cases are in `fixtures/lifecycle_cases_r2r1.json`; they are
non-cognitive reference tests, not native adapter evidence. R2R2 adds
`fixtures/cognitive_identity_cases.json` D01–D12 covering content-digest
stability across authorized session change, legitimate acquisition digest
change, administrative-only mutation, identical-content wrong learner/arm/run/
experiment/seed rejection, unauthorized session continuation, authorized
cold-reload replay idempotency, examination admin record without cognitive
change and invalid continuation identity. All R2R1 I01–I16/S01–S06 and original
L01–L11 cases are preserved.

## 4. Event idempotency and durable ledger

The adapter/runtime lifecycle MUST maintain a durable append-only event ledger
stored in administrative protocol state (separate from persistent cognitive
state; see `LIFECYCLE_INTEGRITY_CONTRACT.md`). For each accepted `event_id`,
the ledger records: full identity tuple, canonical event digest
`tril-event-v1` (identity tuple + `event_id` + `op` + canonical operation
payload; excludes `request_id`/retry metadata), evidence digest, request ID of
original attempt, resulting response/commitment references, status, and
persistence metadata. Rules:

1. **Identical educational event retry** (same `event_id`, same full identity
   scope, same `tril-event-v1` digest and evidence digest, new or same
   `request_id`): MUST NOT execute the cognitive operation again or produce
   another learning mutation/commitment; return original outcome with
   `replayed:true` (and original response reference) idempotently.
   `request_content_sha256`/ids are verified independently.
2. **Conflicting duplicate event** (same `event_id`, same identity scope,
   different event digest or different evidence): fail closed — reject as
   `protocol_status="protocol_violation"`/explicit conflict protocol error,
   never execute or overwrite ledger; record both digests for audit.
3. **Cross-learner / cross-arm / cross-experiment / cross-run / cross-seed
   replay** (same `event_id`/request presented under another identity): reject
   as protocol/identity violation; no state leakage; durable ledger scoped per
   full identity tuple.
4. **Replay protection survives save and cold reload:** ledger contents are
   persisted in administrative state and included in the snapshot manifest; after
   verified cold reload, a replay of an already committed event must still be
   rejected/idempotent rather than re-executed. Authorized continuation records
   are also persisted in admin state and bind a new session to the restored
   snapshot without weakening event deduplication.
5. **Request correlation independently verifiable:** response echoes
   `request_id` and `event_id`; if `request_content_sha256` is supplied,
   lifecycle independently recomputes `tril-request-v1` digest of received
   canonical request bytes and rejects mismatch (`correlation_mismatch`).
   Transport client/server replay detection (René Phase16 ledger) is
   complementary, not a substitute for durable event idempotency.
6. **No exactly-once claim:** R2R1 does not claim crash-safe exactly-once
   execution as a demonstrated capability from schema or in-memory retry
   checks. The durable transaction requirement for the future native adapter
   is: append event intent/key and learning mutation atomically, or fail closed
   without applying the learning mutation; crash/recovery must recover from a
   consistent event-ledger/cognitive-state/admin-state tuple or mark the event
   failed/unknown for explicit reconciliation. Native atomic implementation is
   not present in this design.

## 5. Administrative protocol state and cognitive state separation

The durable ledger/correlation/continuation records are administrative state,
not educational knowledge. They must never be exposed to native learner
input as evidence, teaching material, context or a hidden answer source;
learners cannot read or modify evaluator-owned state. `tril-admin-state-v1`
digest is recorded separately (`event_ledger_sha256` in the mutable/snapshot
manifest) and may change for examination bookkeeping while `tril-state-v1`
remains unchanged. Synthetic state-scope cases S01–S06 cover positive and
negative distinctions.

## 6. Retries, crash, recovery and error attribution

- **Request timeout/transport loss before response:** learner may have applied
  mutation; retry with same `event_id` hits ledger: if committed, return
  original result (`replayed:true`); if intent recorded but state commit
  incomplete, recovery fails closed or completes deterministically from
  durable transaction; never duplicate mutation.
- **Crash during save/reload:** fail closed on manifest/hash mismatch; prior
  snapshot remains intact; no partial state restoration; event ledger,
  cognitive state and admin state are restored only as a verified consistent
  pair; corrupted or mismatched snapshot/identity rejected before restoration.
- **Conflicting duplicates** never silently overwrite; fail closed and are
  reported as protocol/identity integrity failures distinct from cognitive
  unsupported/abstain outcomes.
- **Error attribution:** `transport_status=ok` only means message moved;
  `protocol_status` reports request acceptance/rejection/profile/protocol
  integrity; `learner_outcome` and `cognitive_outcome` report learner result.
  Retry/idempotency replay is a protocol-level outcome; it must not be reported
  as a new acquisition or new learner commitment. Schema validation enforces
  shape/patterns/required fields and status conditionals only; equality of
  echoes, event/evidence digest equality, complete-scope comparison, ledger
  persistence, continuation validation, cross-scope rejection and crash
  recovery are runtime lifecycle responsibilities. No adapter is implemented
  here.
