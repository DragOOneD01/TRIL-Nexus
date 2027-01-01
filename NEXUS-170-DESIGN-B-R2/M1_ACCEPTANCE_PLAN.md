# NEXUS-170-DESIGN-B-R2 — M1 Acceptance Plan

**Status:** DESIGN ONLY; `native_adapter_implementation=NOT_STARTED`;
`native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `joint_approval=PENDING`;
`capability_promotion=NONE`.

## Validation tiers (preserve R1R1 methodology)

- **Tier 1 — Schema integrity:** all executable R2 entry points valid
  (request/response envelopes + 8 operation payloads), all references resolve,
  validators constructed, invalid root probes rejected; legacy R1R1 schemas
  also checked read-only.
- **Tier 2 — Schema conformance:** preserve 26 positive + 37 negative R1R1
  fixtures as immutable historical regression evidence (validate originals
  against frozen R1R1 schemas; explicit migrated counterparts validated against
  R2 schemas and written by runner); validate R2 own fixtures; synthetic cases
  for identity separation/retry, conflicting duplicates, cross-learner/arm
  identity, incorrect schema-valid state hash, canonicalization vectors
  V01–V12, evidence accounting inconsistencies, unsupported feedback, raw vs
  structured isolation, persistent-state mutation restrictions; synthetic
  lifecycle reference cases L01–L11 (test-only checker).
- **Tier 3 — Design and lifecycle consistency:** source manifest hashes,
  native operation mapping/source references, decision register completeness,
  reconciliation matrix, status/capability matrices, canonicalization vectors,
  contract docs consistency, lifecycle invariants via test-only synthetic
  reference fixtures (not native adapter).
- **Tier 4 — Native integration:** `NOT_RUN` (requires approved native staged
  adapter). No native execution, no mock-as-native claim.
- **Tier 5 — Independent cognitive evaluation:** `NOT_RUN`; René retains
  independent sealed exams/keys; no sealed items generated/accessed.

## M1 acceptance criteria (for future adapter, not executed now)

1. Executable R2 schema entry points enforce closed envelopes/payloads,
   version/profile consts, required capability declaration, identity/status
   conditionals; all valid fixtures accepted and all negative fixtures rejected
   as expected; original R1R1 63/63 pass against legacy schemas; migrated
   counterparts pass against R2; canonical vectors pass; lifecycle reference
   cases pass expected outcomes. **Schema validation is not lifecycle or
   cognitive validation.**
2. Lifecycle acceptance on real adapter (Tier 4, future): reset identity/core
   hash/isolation; bounded teach/observe native routing; structured query
   read-only state hash equality with independent recomputation; honest
   raw-language unsupported/abstain; inspect diagnostic-only; save manifest +
   byte hashes; cold-reload fresh process identity-failure/corruption
   fail-closed and state digest reproducibility; event replay/idempotency and
   cross-learner/arm rejection using durable ledger; wrong state hash and
   other-learner identity rejected at runtime even when schema-valid.
3. Feedback/autonomy acceptance: no tutor-directed policy accepted; manual
   retraction/conflict recorded/unsupported autonomous revision exposed
   honestly; evaluation categories reported separately; learner epistemic
   autonomy invariant preserved.
4. Resource/accounting acceptance: offered/processed/consumed/rejected counts
   reconcile with item ledger and resource consumption; duplicate/retry/cold
   reload no double count; startup vs steady-state costs separated.
5. No promotion without executed independent evidence; Tier 5 independent
   cognitive evaluation remains NOT_RUN until separate approved experiment.

## Current status reporting

Report separately: design completeness `COMPLETE/PARTIAL/BLOCKED`; schema
validation; lifecycle design validation; joint approval `PENDING`; native
adapter implementation `NOT_STARTED`; native inference `NOT_RUN`; training
`NOT_RUN`; independent cognitive evaluation `NOT_RUN`; historical mechanisms
modified `NONE`; capability promotion `NONE`. Final candidate status only if
all required design deliverables/applicable validation checks pass:
`M1_JOINT_CONTRACT_FINALIZATION_CANDIDATE_READY_FOR_REVIEW`; otherwise report
precise unresolved blockers.
