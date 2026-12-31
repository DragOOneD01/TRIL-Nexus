# NEXUS-170-DESIGN-B-R1R1 — Validator Remediation of Contract Integrity and Learner Epistemic Autonomy

**Status as authored:** `REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING`  
**Execution scope:** `DESIGN_ONLY`  
**Parent contract:** `NEXUS-170-DESIGN-B`  
**Validator-remediation parent:** `NEXUS-170-DESIGN-B-R1`  
**Architecture modification:** PROHIBITED  
**Native learner execution:** PROHIBITED  
**Joint approval:** `PENDING`  
**Native conformance:** `NOT_RUN`  
**Cognitive evaluation:** `NOT_RUN`  
**Training calls:** `0`  
**Inference calls:** `0`  
**Promotion:** `NONE`

This is a **validator-only remediation** of `NEXUS-170-DESIGN-B-R1` (itself the
design-only contract revision of `NEXUS-170-DESIGN-B` against evaluator Phase
14C at pinned commit `0c8636b0fd1715235963206beb5262ac98781ff6`). Maintainer
validation of R1 independently reported **63/63 fixtures PASS** with two
validator check failures: Tier 1 executable entry-point accounting (the runner
constructed validators for all 11 schema documents including the shared
definition library but compared against 10 executable entry points) and Tier 3
case-sensitive fairness document matching (`Supervision` vs `supervision`).
R1R1 fixes only the validator:

- **Entry-point accounting:** the runner now explicitly verifies the exact
  expected **10 executable entry-point identities** (request envelope, response
  envelope, and eight operation payload entry points); `common.defs.json` is
  distinguished as a shared definition library and is never counted or
  constructed as an executable entry point. Every expected entry point must
  exist, resolve its root `$ref` to its target definition and reject its
  known-invalid probe.
- **Fairness document validation:** required terms and document text are
  normalized with `casefold` + whitespace normalization before matching; all
  existing substantive fairness terms (Arms A–D, order, supervision, exposure,
  prerequisite, resource, no additional educational exposure, baseline,
  mandatory abstention) are preserved. The fairness contract itself is
  **unchanged**.
- **Validator regression self-checks:** simulated missing executable entry
  point must be detected; shared library must be distinguished from executable
  entries; mixed-case fairness document must pass; actually removing required
  fairness terms (`Arm D`, `Supervision`) from the tested text must still fail.

All 26 positive and 37 negative fixtures, mandatory probes R01–R09, schemas,
contract semantics, cognitive responsibility boundaries and
`LEARNER_EPISTEMIC_AUTONOMY.md` are preserved unchanged from R1. No earlier
file was edited. No production adapter, cognitive mechanism, training, inference
or examination was implemented or run.

## Validation command (single line, owner-run)

The project `.venv-neural` interpreter does not currently have `jsonschema`
installed; the system Python 3.14 environment has `jsonschema` 4.26.0 (verified
during authoring). Run the complete permitted suite with:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R1R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R1R1\runs\design-validation-v1
```

If that output folder already exists, use `runs\design-validation-v2` instead.
The run creates a fresh versioned directory and writes:

- `runs\<run>\summary.json` — combined design + schema conformance summary;
- `runs\<run>\schema-conformance\summary.json` — Tier 1–3 runner summary;
- `runs\<run>\schema-conformance\fixture-results.json` — per-fixture
  expected-versus-actual outcomes for all **63 fixtures** (26 valid, 37 negative).

`REVISED_JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW` is expected only if the
owner-run validator reports all design checks and schema tiers complete; if
validation has not been executed the correct status remains
`REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING`.

## What is in this package

- `REPORT.md` — source integrity, reproduced/partial/non-reproduced/new issues,
  changes, entry points, counts, lifecycle and native gaps, review decisions.
- `SOURCE_MANIFEST.json` — hash-pinned parent, learner-design, evaluator,
  audit, frozen baseline and native-reference provenance.
- `JOINT_CONTRACT_PROPOSAL.md` — R1 joint contract candidate (version
  `0.3-proposed-joint-r1`).
- `LEARNER_EPISTEMIC_AUTONOMY.md` — explicit invariant and obligations.
- `FIELD_RECONCILIATION_MATRIX.md` + `field_reconciliation_matrix.json` — 60
  rows with classification, resolution, schema/lifecycle split and fixtures.
- `STATUS_COMPATIBILITY_MATRIX.md` — four status dimensions, allowed/prohibited
  combinations and derivations.
- `COGNITIVE_RESPONSIBILITY_MATRIX.md`, `LEARNER_STATE_CONTRACT.md`,
  `EVIDENCE_AND_COMMITMENT_CONTRACT.md`, `EXAMINATION_ISOLATION_CONTRACT.md`,
  `EXPERIMENTAL_FAIRNESS_CONTRACT.md` — revised domain contracts.
- `MINIMAL_NATIVE_CONFORMANCE_PLAN.md`, `NATIVE_IMPLEMENTATION_GAPS.md`,
  `JOINT_REVIEW_QUESTIONS.md`, `CHANGELOG_FROM_DESIGN_B.md`,
  `REMEDIATION_TRACEABILITY_MATRIX.md`.
- `schemas/` — Draft 2020-12 shared definitions plus executable request,
  response and eight operation-payload entry points (see `schemas/README.md`).
- `fixtures/valid/` (26) and `fixtures/negative/` (37) — synthetic schema
  fixtures including mandatory regression probes R01–R09.
- `tests/run_schema_conformance.py` — executable Tier 1–3 runner using
  `jsonschema` Draft 2020-12; explicit executable entry-point identity
  accounting, normalized fairness document matching, validator regression
  self-checks; reports Tier 4/5 as `NOT_RUN`.
- `validate_design.py` — single entry point that runs the runner and design
  checks into a fresh versioned run directory; summary includes
  `validator_regressions` and `entry_point_accounting`.

## Boundaries

Schema structural rejection is not proof of semantic isolation; free-text
semantic leakage, lifecycle equality, referential integrity, replay,
session/arm isolation, state-hash equality and snapshot atomicity remain
lifecycle/evaluator responsibilities. Tier 4 lifecycle integrity is `NOT_RUN —
REQUIRES_NATIVE_ADAPTER`; Tier 5 native cognitive evaluation is `NOT_RUN —
REQUIRES_APPROVED_NATIVE_EXPERIMENT`. The contract remains a proposal until
jointly reviewed and approved by the maintainer and independent evaluator.

**Education supplies evidence and opportunities to learn. Cognition remains the
responsibility of the learner.**
