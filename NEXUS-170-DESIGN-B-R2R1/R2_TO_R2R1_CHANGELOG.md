# NEXUS-170-DESIGN-B-R2 → R2R1 Changelog

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.
R2R1 is a targeted corrective revision of R2, not a contract redesign. It
preserves the R2 wire version/profile (`0.4-proposed-joint-m1` /
`tril-educational-interface/0.4-proposed-joint-m1` / `m1_profile="m1-candidate-r2"`)
because no wire incompatibility required a version bump; schema metadata `$id`
paths are updated to the R2R1 package namespace. No native code, adapter,
inference, training or historical artifact was modified or executed.

## 1. Canonical serialization correction (TRIL-CJ-1)

- Reproduced R2 reference defect: admitted numeric value `0.000001`
  serialized as `1e-6` instead of ECMAScript/JCS `0.000001`.
- Corrected `tests/tril_canonical.py`: ECMAScript/JCS shortest round-trip
  number serialization with decimal/exponent thresholds (`0.000001` decimal,
  `1e-7` exponent, `1e20` decimal, `1e21`→`1e+21`, `-0.0`→`0`), lowercase
  exponent with explicit sign/no leading zeros, equivalent spellings
  canonicalized identically, finite-only and safe integer literal restriction.
- Fixed lone-surrogate key rejection (R2 raised `UnicodeEncodeError` during
  key sort; R2R1 rejects lone surrogates in keys and values during strict
  parsing with `CanonicalError('lone_surrogate')`) and invalid UTF-8 decode
  handling.
- Explicitly documented TRIL-CJ-1 as a restricted RFC 8785 profile rather than
  claiming unrestricted JCS conformity.
- Preserved V01–V12 unchanged; added V13–V28 covering numeric thresholds,
  negative zero, safe integer boundaries, unsafe integer rejection, equivalent
  spellings, UTF-16 key ordering, lone surrogate key/value rejection, published
  RFC 8785 Appendix B numeric samples, and new digest scopes. Accepted outputs
  V13–V27 were independently cross-checked with Node.js v26.15.0/V8; V28 domain
  digests computed independently; limitation recorded.
- Added digest scopes `tril-admin-state-v1`, `tril-snapshot-manifest-v1`,
  `tril-continuation-v1`; kept `tril-state-v1` persistent-cognition-only.

## 2. Identity and replay correction

- Reproduced R2 checker defect: wrong experiment/run/session accepted as
  idempotent replay whenever learner/arm and event digest matched.
- Rewrote `IDENTITY_AND_REPLAY_CONTRACT.md`: complete identity scope
  (`experiment_id`, `learner_id`, `run_id`, `session_id`, `arm_id`, `seed`,
  `request_id`, `event_id`, `evidence_id`, `feedback_id`,
  `learner_response_id`, `commitment_id`, `snapshot_id`, `continuation_id`);
  stable-vs-change rules; verified cold-reload continuation record binding
  old/new session + snapshot/state/core/manifest digests; explicit distinction
  of same-session retry, new-request same-event retry, authorized cold-reload
  continuation, unauthorized cross-session replay, cross-learner/arm/experiment/
  run/seed replay, conflicting duplicate, replay after cold reload, duplicate
  event with different evidence and invalid continuation.
- Preserved original R2 L01–L11 cases/checker path as legacy regression;
  added strict R2R1 identity/replay cases I01–I16 and state-scope S01–S06.
- No exactly-once claim; durable admin behalf ledger/transaction requirements
  defined for future implementation only.

## 3. Manifest completeness correction

- Reproduced R2 checker defect: a manifest listing only `journal.json` with a
  valid hash was accepted although independent required artifacts were absent.
- Added `SNAPSHOT_MANIFEST_REQUIREMENTS.json`: expected required inventory is
  derived from the versioned requirements + approved architecture baseline +
  enabled components, never solely from supplied manifest; distinguishes
  required frozen, required persistent cognitive, required administrative,
  explicitly optional, state-dependent/conditional, evaluator-owned excluded
  artifacts; defines path/traversal/symlink/duplicate/unexpected/exact
  correspondence/raw-byte-hash/manifest-digest/frozen-identity/learner-scope/
  admin-digest/component-hash/state-hash/sub-manifest-digest checks and
  fail-closed pre-restoration semantics.
- Added `tests/lifecycle_reference.py` manifest checker and M01–M19 synthetic
  cases (complete valid, missing required, missing optional accepted,
  unexpected, duplicate identity, incorrect artifact hash, incorrect manifest
  hash, correctly hashed incomplete, wrong learner, wrong frozen identity,
  path traversal, partial restore attempt blocked before restoration, symlink,
  evaluator artifact forbidden, wrong state hash/admin digest/mutable/frozen
  sub-manifest/component hash).

## 4. Administrative protocol state vs cognitive state

- Separated persistent cognitive state (`tril-state-v1`), administrative
  protocol state (`tril-admin-state-v1` / `event_ledger_sha256`), frozen
  component manifest (`tril-manifest-v1`), mutable manifest
  (`tril-mutable-state-v1`), full snapshot manifest
  (`tril-snapshot-manifest-v1`), event semantics (`tril-event-v1`),
  request/response/evidence markers, continuation (`tril-continuation-v1`).
- Examination read-only immutability applies to **persistent cognitive state**;
  administrative records/replay entries created by an examination query are
  explicitly accounted and may change admin digest; transient cognition remains
  allowed and excluded from persistent digest; evaluator-owned state stays in
  evaluator custody and learner access/mutation forbidden; admin state cannot
  be used as educational evidence.
- Updated `LIFECYCLE_INTEGRITY_CONTRACT.md`, `EXAMINATION_ISOLATION_CONTRACT.md`,
  `EVIDENCE_ACCOUNTING_CONTRACT.md`, `CANONICAL_SERIALIZATION_SPEC.md` and
  added S01–S06 + M16 + V28.

## 5. Exact current learner baseline and integration boundaries

- Added `CURRENT_LEARNER_BASELINE.json` / `.md` and
  `NATIVE_INTEGRATION_BOUNDARIES.md`: exact components L, W, P, C, S, R11
  Tier-4, R12/R12R1 and actual HRL/Frontier selector invocation with source
  paths/lines, callables/signatures, required checkpoints/journals,
  dependencies, acquisition/mobilization/composition/verification/revision/
  recovery mechanisms, HRL involvement, integration boundaries, historical
  validation evidence and unsupported behavior.
- Recorded mandatory conclusion: **no single existing native learner entry
  point exposes all eight educational operations**; R12 is standalone from
  L/W/P/C/S/Tier-4; HRL is invoked only by R12/R169A discovery; NEXUS-169A
  examines only R12R1 (32/64, category failures); NEXUS-169B is a read-only
  comparison with raw-language unsupported/FAIL for current native chain.
- Recorded René preliminary R12 external pilot as preliminary externally
  reported evidence only; not reproduced, no exam items reconstructed, not an
  M1 dependency.
- Verified local HEAD vs native baseline: only design/audit directories added;
  no native source file changed.

## 6. Regression, validation tooling and preserved history

- Preserved R1R1 legacy schemas/fixtures (12 schema files, 26 positive + 37
  negative fixtures) and preserved R2 originals byte-identically under
  `legacy/r2/` (12 schema files, 4 valid + 8 negative fixtures + 11 original
  lifecycle cases).
- Added R2R1 extra schema fixtures (3 valid + 3 negative) and integrated
  original R2 fixtures against preserved R2 schemas and R2R1 schemas.
- Updated `tests/run_schema_conformance.py`, `validate_design.py`,
  `SOURCE_MANIFEST.json`, `NATIVE_OPERATION_MAPPING.json/.md`,
  `JOINT_DECISION_REGISTER.md` (24 rows) and
  `CONTRACT_RECONCILIATION_MATRIX.json` (22 rows) with R2R1 correction rows.
- Added R2 defect reproduction probes using the original R2 canonical module
  and original R2 runner functions read-only; documented in
  `INTEGRITY_DEFECT_REPRODUCTION.md`; validator reports
  `integrity_defect_reproduction`, `canonicalization_validation`,
  `identity_and_replay_reference_validation`,
  `manifest_completeness_reference_validation`,
  `current_learner_baseline_identification`, `schema_validation`,
  `historical_regression_validation`.
- `LEARNER_EPISTEMIC_AUTONOMY.md` remains byte-identical to R1R1.
- R2R1 final candidate status only after owner validation:
  `M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`. Tier 4
  and Tier 5 remain `NOT_RUN`; joint approval `PENDING`; no native
  implementation started; promotion `NONE`.
