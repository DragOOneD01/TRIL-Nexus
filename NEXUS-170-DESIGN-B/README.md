# NEXUS-170-DESIGN-B — Joint Educational Contract Reconciliation (DESIGN ONLY)

**Status: `JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW` · DESIGN ONLY ·
`joint_approval=PENDING` · `native_conformance=NOT_RUN` ·
`cognitive_evaluation=NOT_RUN` · `promotion=NONE`.**

Read-only design reconciliation of the learner-side
`NEXUS-170-DESIGN-A/` and the evaluator-side
`tire0011/tril-nexus-evaluation` `phase14c/` draft at pinned commit
`0c8636b0fd1715235963206beb5262ac98781ff6`. Requires joint maintainer +
independent evaluator approval before any implementation, training, inference,
adapter or native conformance run.

## Required deliverables

- `REPORT.md` — source revisions/integrity, counts, agreements/incompatibilities,
  proposed resolutions, open decisions, native gaps, validation readiness,
  zero-execution confirmations.
- `SOURCE_MANIFEST.json` — pinned revisions and SHA-256 hashes for local
  learner-side design, authoritative audits, frozen R169-A/B baselines and all
  45 inspected evaluator `phase14c/` files.
- `FIELD_RECONCILIATION_MATRIX.md` + `field_reconciliation_matrix.json` —
  60 field-level rows with both definitions, classifications, native
  dependencies, proposed reconciled definitions, rationale, gaps and
  joint-approval flags.
- `JOINT_CONTRACT_PROPOSAL.md` — reconciled joint contract proposal v0.2.
- `schemas/joint_contract.v0_2.proposal.schema.json` + `schemas/README.md` —
  proposed Draft 2020-12 joint candidate, explicitly pending joint approval.
- `COGNITIVE_RESPONSIBILITY_MATRIX.md` — tutor/interface/learner/evaluator
  responsibility boundaries and WP-D commitment-feedback mapping.
- `LEARNER_STATE_CONTRACT.md` — immutable mechanisms vs mutable acquired
  knowledge vs transient state, hash/reset/save/reload/isolation/failure.
- `EVIDENCE_AND_COMMITMENT_CONTRACT.md` — evidence kinds, item-level offering/
  processing/consumption/rejection accounting, commitment-linked feedback.
- `EXAMINATION_ISOLATION_CONTRACT.md` — read-only exam, outcome semantics,
  evaluator gold/scoring boundary, schema-vs-lifecycle checks.
- `EXPERIMENTAL_FAIRNESS_CONTRACT.md` — Arms A/B/C/D, axes, COGS 280 caveats,
  matched budgets/seeds/retention, unavoidable mismatches.
- `MINIMAL_NATIVE_CONFORMANCE_PLAN.md` — 15-step design-only lifecycle + 9
  negative controls, existing callables/adapter responsibilities/acceptance/
  blockers.
- `NATIVE_IMPLEMENTATION_GAPS.md` — implementation gap inventory (G01–G17).
- `JOINT_REVIEW_QUESTIONS.md` — agreed principles, proposed resolutions,
  unresolved disagreements, missing native capabilities, approval decisions.
- `CHANGELOG_FROM_BOTH_DRAFTS.md` — what was retained/changed/added from each
  draft.
- `validate_design.py` — read-only design/package validator (JSON parse,
  source hash manifest, field-row classifications, schema proposal markers,
  required deliverables); does NOT execute learner or claim native conformance.

## Validation command (design-only, fresh output folder)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-DESIGN-B\validate_design.py --out .\NEXUS-170-DESIGN-B\runs\design-validation-v1
```

If the folder exists, use `design-validation-v2`. Send
`NEXUS-170-DESIGN-B\runs\design-validation-v1\summary.json` and
`NEXUS-170-DESIGN-B\REPORT.md`.

## Stop condition

This package is a proposal only. No implementation, adapter, production code,
training, model inference, examination execution, new cognitive mechanism,
automatic commit/push or change to frozen artifacts is authorized. Maintainer
and independent evaluator must jointly review/approve the proposed contract and
the minimal native conformance experiment before any subsequent implementation.
