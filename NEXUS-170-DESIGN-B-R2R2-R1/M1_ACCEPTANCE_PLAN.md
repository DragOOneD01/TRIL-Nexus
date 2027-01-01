# NEXUS-170-DESIGN-B-R2R2-R1 — M1 Acceptance Plan (unchanged scope; freeze clarifications integrated)

**Status:** DESIGN ONLY; `native_adapter_authorization=NOT_GRANTED`;
`native_adapter_implementation=NOT_STARTED`;
`native_inference=NOT_RUN`; `training=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `joint_approval=PENDING`;
`capability_promotion=NONE`.

## Validation tiers (preserve R1R1/R2 methodology)

- **Tier 1 — Schema integrity:** all 10 executable R2R1 entry points valid
  (request/response envelopes + 8 operation payloads), all references resolve,
  validators constructed, invalid root probes rejected; preserved R1R1 and R2
  schemas also checked read-only.
- **Tier 2 — Schema conformance / synthetic reference validation:**
  - preserve 26 positive + 37 negative R1R1 historical fixtures as immutable
    regression against frozen R1R1 schemas; explicit test-only migrated
    counterparts (63) validated against R2R1 schemas and written by runner;
  - preserve original R2 12 schema fixtures + 11 lifecycle cases under
    `legacy/r2/`, validate R2 originals against preserved R2 schemas and R2R1
    schemas; validate R2R1 extra schema fixtures (3 valid + 3 negative);
  - preserve V01–V12 unchanged and validate V01–V28; validate original L01–L11
    legacy cases plus strict R2R1 identity/replay I01–I16, state-scope S01–S06,
    manifest-completeness M01–M19; run R2 defect reproduction probes;
  - cover targeted defects/clarifications: identity separation, conflicting
    duplicates, cross-learner/arm/experiment/run/seed identity, schema-valid
    wrong state hash/other learner, canonicalization edge cases, evidence
    accounting inconsistencies, unsupported feedback, raw vs structured
    isolation, persistent-cognitive mutation restrictions vs allowed transient/
    administrative/evaluator separation, manifest completeness/path/symlink/
    duplicate/unexpected/hash/digest/restoration-gate cases.
- **Tier 3 — Design and lifecycle consistency:** source manifest native/R1R1/R2
  tree hashes, baseline source/summary/HRL checkpoint hashes, evaluator
  Phase15/16 pinned 28 file hashes, native operation mapping source/line
  references, decision register/matrix (14 required topics + R2R1 correction
  rows), canonicalization vectors, contract docs consistency, exact learner
  baseline/mandatory no-single-entry-point conclusion, integration boundaries,
  defect reproduction completeness. Synthetic reference checkers are test-only,
  not native adapter/lifecycle enforcement.
- **Tier 4 — Native integration:** `NOT_RUN` (requires approved native adapter).
  No native execution, no mock-as-native claim.
- **Tier 5 — Independent cognitive evaluation:** `NOT_RUN`; René retains
  independent sealed exams/keys; no sealed items generated/accessed.

## M1 acceptance criteria (for future adapter, not executed now)

1. Executable R2R1 schemas enforce closed envelopes/payloads, version/profile
   consts, required capability declaration, identity/status conditionals; all
   valid fixtures accepted and negative fixtures rejected as expected; original
   R1R1 63/63 pass against legacy schemas/migrated counterparts; R2 originals
   pass; canonical vectors V01–V28 pass; original L01–L11 and strict R2R1
   identity/state/manifest reference cases pass expected outcomes; defect
   reproduction COMPLETE. **Schema/reference validation is not lifecycle or
   cognitive validation.**
2. Lifecycle acceptance on real adapter (Tier 4, future): reset identity/core
   hash/isolation; bounded teach/observe native routing; structured query
   read-only persistent cognitive state hash equality with independent
   recomputation; admin records separately accounted; honest raw-language
   unsupported/abstain; inspect diagnostic-only; save complete independent-
   inventory manifest + raw byte hashes + manifest digest; cold-reload fresh
   process identity-failure/corruption/incomplete/path-traversal/symlink
   fail-closed and persistent state digest reproducibility; event
   replay/idempotency and complete-scope rejection using durable admin ledger;
   verified authorized continuation; no partial restoration; atomicity/crash
   recovery requirements implemented and tested separately.
3. Feedback/autonomy acceptance: no tutor-directed policy accepted; manual
   retraction/conflict recorded/unsupported autonomous revision exposed
   honestly; evaluation categories reported separately; learner epistemic
   autonomy invariant preserved; no parser/linguistic veto over HRL/evidence.
4. Resource/evidence accounting acceptance: offered/processed/consumed/rejected
   counts reconcile with item ledger and resource consumption; duplicate/retry/
   cold reload no double count; provenance categories distinct; startup vs
   steady-state costs separated; admin records never count as educational
   evidence.
5. No promotion without executed independent evidence; Tier 5 independent
   cognitive evaluation remains NOT_RUN until separate approved experiment.

## R2R2 freeze clarification acceptance additions

Before native implementation authorization, R2R2 also requires: historical
tree digest clarification `COMPLETE` with historical digest reproduction/Git
source provenance/checkout verification statuses PASS (or explicit limitation);
resource-budget clarification `COMPLETE` with resource accounting reference
validation PASS; canonical numeric closure PASS; cognitive identity continuity
PASS; schema and historical regression PASS; compatibility decisions (V17→V29
numeric narrowing, content-only `tril-state-v1`, optional resource accounting/
`UNAVAILABLE` values, historical identity distinction) explicitly documented
for joint approval. Tier 4 native integration and Tier 5 independent cognitive
evaluation remain `NOT_RUN`.

## Current status reporting

Report separately: historical tree-digest clarification
`COMPLETE/PARTIAL/BLOCKED`; historical digest reproduction
`PASS/FAIL/NOT_RUN/UNAVAILABLE`; Git source provenance verification
`PASS/FAIL/NOT_RUN`; checkout-byte verification `PASS/FAIL/NOT_RUN`;
resource-budget clarification `COMPLETE/PARTIAL/BLOCKED`; resource-accounting
reference validation `PASS/FAIL/NOT_RUN`; canonical numeric closure
`PASS/FAIL/NOT_RUN`; cognitive identity continuity `PASS/FAIL/NOT_RUN`;
schema validation `PASS/FAIL/NOT_RUN`; historical regression validation
`PASS/FAIL/NOT_RUN`; joint approval `PENDING`; native adapter authorization
`NOT_GRANTED`; native adapter implementation `NOT_STARTED`; native inference
`NOT_RUN`; training `NOT_RUN`; independent cognitive evaluation `NOT_RUN`;
historical mechanisms modified `NONE`; capability promotion `NONE`.
R2R1 legacy fields (integrity defect reproduction `COMPLETE/PARTIAL/BLOCKED`;
canonicalization validation `PASS/FAIL/NOT_RUN`; identity and replay reference
validation `PASS/FAIL/NOT_RUN`; manifest completeness reference validation
`PASS/FAIL/NOT_RUN`; current learner baseline identification
`COMPLETE/PARTIAL/BLOCKED`; schema validation `PASS/FAIL/NOT_RUN`; historical
regression validation `PASS/FAIL/NOT_RUN`; joint approval `PENDING`; native
adapter implementation `NOT_STARTED`; native inference `NOT_RUN`; training
`NOT_RUN`; independent cognitive evaluation `NOT_RUN`; historical mechanisms
modified `NONE`; capability promotion `NONE`. Final candidate status only if
all four R2R2 clarification groups are resolved, required validation passes and
remaining compatibility decisions are explicitly documented:
`M1_JOINT_CONTRACT_FREEZE_CANDIDATE_READY_FOR_APPROVAL`; otherwise report
precise unresolved blockers. R2R1 baseline/integration documentation remains
unchanged and authoritative.
