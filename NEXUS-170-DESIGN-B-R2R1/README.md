# NEXUS-170-DESIGN-B-R2R1 — M1 Contract Integrity and Current Learner Baseline

**DESIGN ONLY · `joint_approval=PENDING` · `native_adapter_implementation=NOT_STARTED` · `native_inference=NOT_RUN` · `training=NOT_RUN` · `independent_cognitive_evaluation=NOT_RUN` · `historical_mechanisms_modified=NONE` · `capability_promotion=NONE`.**

Targeted corrective revision of `NEXUS-170-DESIGN-B-R2`, preserving R2/R1R1 and
all historical experiments unchanged, reconciling R2, R1R1, René's pinned
Phase15/16 evaluator bundle (`61600d13970f1a258b73cf48118cec0fc0baf053`),
René's Phase17 findings, and the exact NEXUS-168/169 learner baseline.

- Protocol `tril-nexus-educational-contract` (version **retained**:
  `0.4-proposed-joint-m1`)
- Schema version **retained**: `tril-educational-interface/0.4-proposed-joint-m1`
- M1 profile **retained**: `m1-candidate-r2`
- Schema metadata `$id` namespace updated to the R2R1 package; no wire
  incompatibility introduced.

No earlier file, native mechanism, checkpoint, journal, manifest or result was
modified. No adapter, inference, training, cognitive experiment, sealed exam
access or new cognitive module/parser/transformer/LLM was implemented or
executed.

## Status fields

Authored status before owner validation; required statuses reported separately:

- Integrity defect reproduction: `NOT_RUN` as authored; expected `COMPLETE`
  only after owner-run probes confirm R2 failures + R2R1 corrected handling
- Canonicalization validation: `NOT_RUN` as authored; expected `PASS`
- Identity and replay reference validation: `NOT_RUN` as authored; expected `PASS`
- Manifest completeness reference validation: `NOT_RUN` as authored; expected `PASS`
- Current learner baseline identification: `COMPLETE` documentation pending
  owner validation (baseline explicitly documented; not a native integration claim)
- Schema validation: `NOT_RUN` as authored; expected `PASS`
- Historical regression validation: `NOT_RUN` as authored; expected `PASS`
- Lifecycle design validation: `NOT_RUN` as authored; expected `PASS`
- Joint approval: `PENDING`
- Native adapter implementation: `NOT_STARTED`
- Native inference: `NOT_RUN`
- Training: `NOT_RUN`
- Independent cognitive evaluation: `NOT_RUN`
- Historical mechanisms modified: `NONE`
- Capability promotion: `NONE`

Final candidate status only if all required design checks pass and baseline/
integration boundaries are documented:
`M1_CONTRACT_INTEGRITY_AND_LEARNER_BASELINE_READY_FOR_JOINT_REVIEW`.
Tier 4 native integration and Tier 5 independent cognitive evaluation remain
`NOT_RUN`. No validation has been executed by the author; this package claims
no PASS.

## Deliverables / authoritative map

- `JOINT_CONTRACT_SPECIFICATION.md` — authoritative R2R1 contract spec
  (wire version/profile retained).
- `JOINT_DECISION_REGISTER.md` + `CONTRACT_RECONCILIATION_MATRIX.json` — 14
  required joint topics + R2R1 correction/baseline rows (24 register rows/22
  matrix rows) with explicit states; no proposed resolution jointly approved.
- `CANONICAL_SERIALIZATION_SPEC.md` + `CANONICALIZATION_VECTORS.json` —
  corrected TRIL-CJ-1 restricted RFC 8785 profile, separate digest scopes,
  preserved V01–V12 + new V13–V28 with independent verification/limitation.
- `LIFECYCLE_INTEGRITY_CONTRACT.md` — reset/save/cold-reload, persistent
  cognitive vs administrative/evaluator/transient state, manifest completeness,
  symlink/path/traversal/fail-closed no-partial-restore, schema-vs-lifecycle
  limits, legacy L05/L06 plus R2R1 cases.
- `SNAPSHOT_MANIFEST_REQUIREMENTS.json` — independent expected-inventory
  authority/requirements for complete snapshot acceptance.
- `IDENTITY_AND_REPLAY_CONTRACT.md` — complete identity scope, stable vs
  change rules, authorized cold-reload continuation, conflicting duplicates,
  evidence conflict, no exactly-once overclaim.
- `EVIDENCE_ACCOUNTING_CONTRACT.md` — item-level accounting, provenance,
  resource units, startup vs steady-state, admin records excluded from
  educational evidence.
- `LEARNER_EPISTEMIC_AUTONOMY.md` — byte-identical R1R1 autonomy principles.
- `EXAMINATION_ISOLATION_CONTRACT.md` — education vs raw-language vs structured
  diagnostics; persistent cognitive immutability, allowed transient cognition,
  separately accounted administrative records, evaluator custody.
- `CURRENT_LEARNER_BASELINE.md` / `.json` — exact NEXUS-168/169 components
  L/W/P/C/S/R11 Tier4/R12-R12R1/HRL and mandatory conclusion: **no single
  existing native learner entry point exposes all eight operations**.
- `NATIVE_INTEGRATION_BOUNDARIES.md` — actual call boundaries, allowed future
  adapter integration responsibilities, forbidden cognition/tutor-directed
  actions, missing infrastructure.
- `NATIVE_OPERATION_MAPPING.md` / `.json` — exact native callables/signatures/
  source lines/dependencies/evidence/gaps for eight operations, baseline
  conclusion and adapter responsibilities.
- `M1_IMPLEMENTATION_SCOPE.md` / `M1_ACCEPTANCE_PLAN.md` — bounded adapter
  scope (no cognition) and Tiers 1–5 validation/acceptance criteria.
- `R2_TO_R2R1_CHANGELOG.md`, `INTEGRITY_DEFECT_REPRODUCTION.md`,
  `R2R1_REGRESSION_REPORT.md`, `R1R1_TO_R2_CHANGELOG.md`,
  `RENE_JOINT_REVIEW_BRIEF.md` — revision history, reproduced defects,
  regression plan/status, concise René brief.
- `SOURCE_MANIFEST.json` — native baseline/local HEAD diff, R1R1/R2 parent
  tree digests, preserved legacy copies, native/baseline source/summary hashes,
  HRL checkpoint hashes, evaluator Phase15/16 pinned file hashes.
- `schemas/` — R2R1 Draft 2020-12 schema entry points (10 executable + shared
  defs), wire version/profile unchanged.
- `legacy/r1r1/` — immutable R1R1 schemas + 26 positive/37 negative fixtures.
- `legacy/r2/` — immutable R2 schemas + 4 valid/8 negative fixtures + 11
  original lifecycle cases.
- `fixtures/valid/` + `fixtures/negative/` — preserved original R2 12 fixtures.
- `fixtures/r2r1/valid` + `fixtures/r2r1/negative` — 6 targeted R2R1 schema
  fixtures.
- `fixtures/lifecycle_cases.json` — preserved original L01–L11.
- `fixtures/lifecycle_cases_r2r1.json` — strict identity/replay I01–I16 and
  state-scope S01–S06 reference cases.
- `fixtures/manifest_cases.json` — manifest completeness M01–M19 reference cases.
- `tests/tril_canonical.py`, `tests/lifecycle_reference.py`,
  `tests/migrate_r1r1_fixtures.py`, `tests/run_schema_conformance.py` —
  test-only canonical/reference/migration/validation code.
- `validate_design.py` — local design validator entry point.

## Local design validation command (single line)

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R2R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R2R1\runs\design-validation-v1
```

The project `.venv-neural` interpreter lacks `jsonschema`; the verified system
Python 3.14 environment has `jsonschema` 4.26.0. If the output folder exists,
use `runs\design-validation-v2`. The validator writes a fresh run directory
with `summary.json`, schema-conformance summary/results, defect-reproduction
results, manifest resolved fixtures and materialized migrated R1R1
counterparts. It performs package/schema/synthetic reference/consistency
validation only; it is **not** native adapter execution, native lifecycle
enforcement, native inference or cognitive validation. Tier 4 native
integration and Tier 5 independent cognitive evaluation remain `NOT_RUN`.

**Stop condition:** await owner review and explicit joint approval before
starting native M1 implementation. No automatic commit/push; promotion remains
`NONE`.
