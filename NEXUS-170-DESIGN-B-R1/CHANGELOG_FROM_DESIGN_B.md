# NEXUS-170-DESIGN-B-R1 — Changelog from DESIGN-B

**Design-only revision; parent `NEXUS-170-DESIGN-B` remains immutable.**
`execution_scope: DESIGN_ONLY` · `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`training_calls: 0` · `inference_calls: 0` · `promotion: NONE`.

## Contract identity

- New candidate identity: protocol `tril-nexus-educational-contract`, version
  `0.3-proposed-joint-r1`, schema_version
  `tril-educational-interface/0.3-proposed-joint-r1`.
- Parent 0.2-proposed-joint schema was a single file with unused root `$defs`;
  R1 splits into executable entry points: `common.defs.json`,
  `request_envelope.schema.json`, `response_envelope.schema.json`, eight
  `ops/*.payload.schema.json`.

## Fixed defects

- **Root entry point**: request/response roots now `$ref` active envelopes;
  empty object rejected. Operation payload entry points added.
- **R01–R09**: paired annotation required; before/after observation state
  required; feedback target required; reload `verify_hashes` bypass removed;
  accepted+protocol_violation prohibited; unknown op/gold fields/interpretation
  fields closed; evidence_need/answer/response_text conditionals added.
- **Tutor-directed cognitive policy**: `requested_policy` removed,
  `feedback_kind: retraction` removed, `revision.policy_outcome` removed.
- **Identity**: `operation` alias removed; `request_id` and `event_id` are
  distinct required identities; `learner_response_id`/`commitment_id` added and
  required for answer provenance; full identity tuple retained.
- **Budget/baseline**: duplicate `resource_budget` removed; single `budgets`;
  baseline object retained with reset compatibility.
- **Query**: raw-language examination vs structured native probe are `oneOf`
  mutually exclusive contracts; no arbitrary context object; structured probes
  labelled diagnostic; no mandatory parser dependency.
- **Observation**: `surface_text`/non-transition variants allowed; annotations
  forbidden in observation-only payloads.
- **State/exam**: three-way state distinction retained; transient cognition
  allowed; read-only hash equality explicitly lifecycle; reload manifest
  required; identity mismatch fails closed.
- **Status matrix**: explicit four-dimension analysis (learner_outcome is a
  derived compatibility projection, not independent), allowed/prohibited
  combinations, distinctions for answer/abstain/unsupported/insufficient/
  contradictory/resource/execution/protocol failure.
- **Arm D**: corrected to no additional educational exposure; baseline answers
  allowed; no mandatory abstention, knowledge removal, disabled competencies or
  forced errors.
- **Validation**: dedicated runner + fixtures (26 positive, 37 negative) with
  expected vs actual outcomes, Tier 1–3 static/synthetic, Tier 4/5 NOT_RUN,
  parent-defect reproduction, no hardcoded success.

## Retained from DESIGN-B

- HRL/Frontier cognitive backbone, no parser/semantic veto, no external
  LLM/agent/hidden solver/evaluator cognition; supplied annotation distinct
  from grounded acquisition; unsupported raw language honest; frozen artifacts
  untouched; COGS 280 supervised form–meaning caveats; native gaps G01–G17
  (renumbered/extended G18); design-only/no training/inference/no promotion;
  unresolved questions preserved unless resolved (see `JOINT_REVIEW_QUESTIONS.md`).

## Explicitly not changed

- No implementation/adapter/training/inference/exam/new cognitive mechanism;
  no modifications to `NEXUS-170-DESIGN-A/`, `NEXUS-170-DESIGN-B/`, frozen
  checkpoints, R169-A/B, audits or `NEXUS-156A`; no automatic commit/push.
