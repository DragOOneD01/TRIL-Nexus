# NEXUS-170-DESIGN-B-R1 — Contract Integrity and Learner Epistemic Autonomy

**Status as authored:** `REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING`  
**Execution scope:** `DESIGN_ONLY`  
**Parent:** `NEXUS-170-DESIGN-B`  
**Architecture modification:** PROHIBITED  
**Native learner execution:** PROHIBITED  
**Joint approval:** `PENDING`  
**Native conformance:** `NOT_RUN`  
**Cognitive evaluation:** `NOT_RUN`  
**Training calls:** `0`  
**Inference calls:** `0`  
**Promotion:** `NONE`

This is a design-only revision of `NEXUS-170-DESIGN-B` remediating maintainer-side
contract findings identified against the 0.2-proposed-joint candidate and the
evaluator-side Phase 14C draft at pinned commit
`0c8636b0fd1715235963206beb5262ac98781ff6`. No earlier file was edited. No
production adapter, cognitive mechanism, training, inference or examination was
implemented or run.

## Validation command (single line, owner-run)

The project `.venv-neural` interpreter does not currently have `jsonschema`
installed; the system Python 3.14 environment has `jsonschema` 4.26.0 (verified
during authoring). Run the complete permitted suite with:

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R1\runs\design-validation-v1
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
  `jsonschema` Draft 2020-12; reports Tier 4/5 as `NOT_RUN`.
- `validate_design.py` — single entry point that runs the runner and design
  checks into a fresh versioned run directory.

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
