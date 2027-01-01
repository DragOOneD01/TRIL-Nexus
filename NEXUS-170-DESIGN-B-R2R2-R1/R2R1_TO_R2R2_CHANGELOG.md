# NEXUS-170-DESIGN-B-R2R1 → R2R2 Changelog

**Status:** DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`; `capability_promotion=NONE`.
R2R2 is the narrow clarification revision of published R2R1 revision
`30bd65984748d0dbd0ba7994a14a82b016361689`. It preserves R2R1/R2/R1R1 and all
historical experiments unchanged; only new `NEXUS-170-DESIGN-B-R2R2` artifacts
were added. Four clarification groups:

1. **Historical tree digest:** added `HISTORICAL_TREE_DIGEST_SPEC.md`,
   `HISTORICAL_TREE_DIGEST_VECTORS.json`, `tests/historical_tree_digest.py`;
   deterministic checkout-byte preimage reproduces R1R1 `1daf5235…`; separate
   Git blob content (`8f214cd7…`), Git object-id (`6e490737…`), LFS/CRLF
   classification and R2R1 published identities recorded; no historical files
   or line-ending configuration modified.
2. **Resource-budget units/accounting:** added `RESOURCE_BUDGET_CONTRACT.md`,
   `tests/resource_reference.py`, `fixtures/resource_cases.json` (R01–R13),
   optional schema `metricCount`/`metricSeconds`/`resourceAccounting`/
   `resourceScopeAccounting` with explicit `UNAVAILABLE`, plus R2R2 schema
   fixtures; updated evidence contract cross-reference; no speculative native
   metrics added.
3. **Canonical numeric closure:** added `CANONICAL_NUMERIC_CLOSURE_REPORT.md`,
   `CANONICALIZATION_VECTORS_R2R2.json` (V29–V42), preserved historical
   `CANONICALIZATION_VECTORS.json` V01–V28 and `legacy/r2r1/tests/tril_canonical.py`;
   current `tests/tril_canonical.py` rejects values whose canonical text is a
   bare integer outside safe range (`1e20` etc) restoring closure; V17
   historical acceptance preserved, R2R2 V29 rejection counterpart added;
   compatibility narrowing marked for joint approval.
4. **Cognitive identity continuity:** added
   `COGNITIVE_IDENTITY_CONTINUITY_REPORT.md`,
   `fixtures/cognitive_identity_cases.json` (D01–D12); `tril-state-v1` is
   content-only; ownership/session/snapshot/continuation identities separately
   verified; `mutable_manifest_projection` no longer embeds `session_id`;
   preserved R2R1 identity/state/manifest/lifecycle cases.

Also updated: `CANONICAL_SERIALIZATION_SPEC.md`,
`LIFECYCLE_INTEGRITY_CONTRACT.md`, `IDENTITY_AND_REPLAY_CONTRACT.md`,
`EXAMINATION_ISOLATION_CONTRACT.md`, `EVIDENCE_ACCOUNTING_CONTRACT.md`,
`JOINT_DECISION_REGISTER.md` (28 rows), `CONTRACT_RECONCILIATION_MATRIX.json`
(26 rows), `SNAPSHOT_MANIFEST_REQUIREMENTS.json`,
`CURRENT_LEARNER_BASELINE.md/.json` (baseline content unchanged; metadata
updated), `NATIVE_OPERATION_MAPPING.md/.json` (metadata updated),
`SOURCE_MANIFEST.json`, `JOINT_FREEZE_CLARIFICATIONS.md`,
`R2R2_REGRESSION_REPORT.md`, `RENE_JOINT_REVIEW_BRIEF.md`, `README.md`,
`REPORT.md`, schemas metadata/optional resource definitions,
`tests/run_schema_conformance.py`, `validate_design.py`.

**Wire compatibility:** protocol/version/profile/schema version retained
(`tril-nexus-educational-contract` / `0.4-proposed-joint-m1` /
`m1-candidate-r2` / `tril-educational-interface/0.4-proposed-joint-m1`); schema
`$id` namespace updated to `170-design-b-r2r2`; resource accounting fields are
optional additive schema extensions with `UNAVAILABLE` values; numeric
narrowing and content-only `tril-state-v1` semantic clarification require
joint approval. No native adapter, inference, training, sealed exam access or
historical modification occurred; Tier 4/5 `NOT_RUN`; final candidate status
only after owner validation:
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`.
