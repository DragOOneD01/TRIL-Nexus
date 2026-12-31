# NEXUS-170-DESIGN-B-R1R1 — Final Report (Validator Remediation)

**Status as authored:** `REVISED_JOINT_CONTRACT_CANDIDATE_VALIDATION_PENDING`  
**Expected after successful permitted validation:** `REVISED_JOINT_CONTRACT_CANDIDATE_READY_FOR_REVIEW`  
**Execution scope:** `DESIGN_ONLY` · **Joint approval:** `PENDING` ·
**Native conformance:** `NOT_RUN` · **Cognitive evaluation:** `NOT_RUN` ·
**Training calls:** `0` · **Inference calls:** `0` · **Promotion:** `NONE`

Validation was prepared but **not executed by the author** (owner prohibits the
agent from running project code/tests). The owner executes the single command
in §9; statuses above are not a claim that validation passed. No result is
fabricated.

## 0. Validator remediation (R1R1 vs R1)

The maintainer independently validated R1 using Draft 2020-12 and reported
**63/63 fixtures PASS**, with two validator-check failures that R1R1 repairs
without changing any contract semantics, fixtures, schemas, fairness contract
or learner epistemic autonomy:

1. **Tier 1 `executable_entry_points` accounting.** R1 constructed 11 schema
   validators (including `common.defs.json`) but compared the count against 10
   executable entry points. R1R1 builds validators only for the explicit
   expected ten executable entry-point identities (request envelope, response
   envelope, eight operation payload entry points), excludes the shared
   definitions library from executable entry points, verifies each root `$ref`
   resolves to its target definition and each entry rejects a known-invalid
   probe. A simulated missing entry point must fail; a simulated shared-library
   validator must be detected as unexpected.
2. **Tier 3 `fairness_document_defines_all_arms_and_arm_d` case matching.**
   Required term `supervision` appears as `Supervision` in the unchanged
   fairness contract. R1R1 normalizes document and required terms with
   `casefold` + whitespace normalization before matching and preserves every
   existing substantive fairness term. Validator regressions verify mixed-case
   documents pass and that genuinely missing terms (`Arm D`, `Supervision`)
   still fail. The fairness contract is not modified.

Validator regression self-check names in the runner summary:
`tier1_schema_integrity.checks.validator_regression_missing_executable_entry_detected`,
`tier1_schema_integrity.checks.validator_regression_shared_library_distinguished`,
`tier3_contract_consistency.checks.validator_regression_case_insensitive_document_matching`,
`tier3_contract_consistency.checks.validator_regression_missing_fairness_term_rejected`.
R1R1 preserves the 26 positive and 37 negative fixtures and mandatory R01–R09
probes byte-identically, and preserves `LEARNER_EPISTEMIC_AUTONOMY.md` and
`EXPERIMENTAL_FAIRNESS_CONTRACT.md` without modification. No acceptance
criterion was weakened.

## 1. Parent source integrity

`SOURCE_MANIFEST.json` hash-pins read-only inputs:

- complete `NEXUS-170-DESIGN-B/` package (19 files including the recorded
  DESIGN-B validation summary);
- complete `NEXUS-170-DESIGN-A/` package (16 files);
- evaluator `tire0011/tril-nexus-evaluation` `phase14c/` at commit
  `0c8636b0fd1715235963206beb5262ac98781ff6` — 45 files hashed in the
  hash-pinned parent manifest (SHA-256 `ab4ab8b1...`), resolved/verified by the
  runner;
- YAML-equivalent JSON audit inputs `NEXUS-170-AUDIT` and
  `NEXUS-170-AUDIT-R1R2` (4 files); frozen baselines R169-A and R169-B
  (2 files); native references R12R1 summary, R12 hypothesis runtime and
  historical `NEXUS-156A/synthesis156a.py` (3 files).

No source outside `NEXUS-170-DESIGN-B-R1R1/` was modified (the R1 directory and
all historical artifacts remain untouched). The historical
NEXUS-156A parse defect (`SyntaxError unmatched ')'` around line 356) remains
untouched, hash-matched and unfixed by design; it is not imported or used as a
functional dependency. Any future implementation needing that pattern must
create a fresh corrected versioned file.

## 2. Independent reproduction of reported findings

Reproduction evidence is recorded in `REMEDIATION_TRACEABILITY_MATRIX.md` and
recomputed by the runner's read-only `parent_defect_reproduction` section
(loads the parent schema but never executes learner code).

### Reproduced

- **Root entry point inactive**: parent schema root is
  `{"type":"object","$defs":{...}}` with no root `$ref`/`required`; `{}` and
  arbitrary objects validate as messages. All mandatory probes R01–R09 are
  accepted at that root entry point.
- **R01** empty object accepted; **R02** prohibited gold fields accepted at
  root (and nested arbitrary `legitimately_available_context` in parent query
  can carry them); **R03** unknown operation accepted at root; **R04**
  supplied semantic interpretation accepted at root / nested context; **R05**
  parent `observeItem` has no conditional requiring tokens+before+after;
  **R06** parent `teachItem` only forbids annotation on non-paired items and
  never requires it for `paired_annotation`; **R07** parent `feedbackItem`
  requires no target; **R08** parent `reloadPayload` permits
  `verify_hashes:false`; **R09** parent `responseEnvelope` has no rule
  prohibiting accepted answer with `protocol_violation`.
- **Tutor-directed policy**: parent `feedbackItem` exposes `requested_policy`
  (`record_conflict`, `retract_then_reobserve`, `abstain_only`) and
  `feedback_kind` includes directive `retraction`; parent `revision` includes
  `policy_outcome` (newly classified N02).

### Partially reproduced / nuanced (not silently treated as fully reproduced)

- **R02/R04 targeted payload level**: parent `queryPayload` has
  `additionalProperties:false`, so top-level unknown gold/interpretation fields
  are rejected by the payload definition; the defect reproduces through the
  inactive root entry point and through the arbitrary
  `legitimately_available_context` object. R1 closes both paths.
- **R03 targeted envelope level**: direct parent `requestEnvelope` validation
  enforces the `op` enum; acceptance occurs only because the root does not
  activate the envelope.
- **`request_id`/`event_id` alias claim**: parent schema keeps them as
  separate fields (`request_id` UUID required, `event_id` optional arbitrary
  string) and has no equality rule; the alias treatment was documented, not
  schema-enforced. R1 makes them required, distinct, typed identities (N03).
- **Arm D**: the parent fairness contract defined Arm D as query-only/zero
  exposure, but the parent conformance plan wording expected
  "abstain/unsupported/empty" for no teaching. The claim that Arm D mandated
  abstention is therefore only partially reproduced (plan level); R1 removes
  any such implication and explicitly permits baseline-knowledge answers.

### Non-reproduced sub-claims

- Parent root is not literally unconstrained for every JSON value: it has
  `"type":"object"`, so non-object scalars are rejected. The reproduced defect
  is specifically that **any object**, including empty or invalid messages, is
  accepted because envelopes are never activated.

### Newly discovered issues (R1 review)

- **N01** tutor policy fields beyond `requested_policy` (`feedback_kind`
  retraction value; `revision.policy_outcome`) — removed/typed as learner-owned
  revision only.
- **N02** `legitimately_available_context` arbitrary object in parent query
  could hide supplied interpretations — R1 raw query has no arbitrary context
  object; only typed public evidence refs.
- **N03** no schema equality or pattern for `event_id`; no separate
  `learner_response_id`/`commitment_id` provenance in response answers —
  separate identities added; answer requires learner-generated IDs.
- **N04** parent `state_hashes` before/after equality for query/inspect was
  prose-only; R1 declares it lifecycle-only and adds explicit read-only/
  examination flags, without pretending schema proves equality.
- **N05** parent feedback response/payload lacks rejected feedback IDs and
  accounting semantics; retained and require conditional checks (not
  schema-proven arithmetic).

## 3. Contract changes

- Joint candidate identity: `protocol=tril-nexus-educational-contract`,
  `version=0.3-proposed-joint-r1`,
  `schema_version=tril-educational-interface/0.3-proposed-joint-r1`.
- Executable Draft 2020-12 entry points split from `common.defs.json`:
  `request_envelope.schema.json`, `response_envelope.schema.json`, and
  `schemas/ops/{reset,teach,observe,feedback,query,save,reload,inspect}.payload.schema.json`.
- Required distinct transport/event identities; required full identity tuple;
  budgets union; baseline object retained with lifecycle hash verification.
- Teach: annotation required exactly for `paired_annotation` and forbidden
  otherwise; supplied supervision never grounded knowledge; `examples` alias
  removed.
- Observe: `observation_type` conditionals for before/after state, single
  state, surface text, demonstration; annotations forbidden.
- Feedback: strict `target_type` evidence-only vs commitment with target
  references; learner-generated `lresp-*`/`cmt-*` provenance; no tutor policy.
- Query: mutually exclusive raw-language examination vs structured native
  probe; raw query closed against gold/interpretation/role/reasoning fields;
  structured probes labelled diagnostic and never reported as raw-language
  results; answer requires `answer` + `learner_response_id` + `commitment_id`
  and nonempty `response_text`.
- Save/reload: manifest required; `verify_hashes` removed; identity mismatch
  forces error statuses.
- Inspect: diagnostic-only allow-list; weights/gold rejected; state hash
  unchanged required.
- Responses: four status dimensions with compatibility matrix and schema
  conditionals prohibiting contradictory combinations; explicit answer,
  abstention, insufficient evidence, contradictory evidence, unsupported,
  resource exhaustion, execution failure and protocol failure semantics.
- Complete constraint classification: JSON Schema vs lifecycle vs evaluator;
  no claim that schema validation proves semantic isolation.

## 4. Tutor-control fields removed / neutrality

Removed from tutor-facing feedback: `requested_policy` and its three policy
values; `feedback_kind: retraction`; `revision.policy_outcome`. Feedback now
carries only identity, target reference, relevant evidence refs, reported
disagreement/correction, typed public observation, optional explanatory
material and note. A tutor assertion remains supplied information and is never
automatically promoted to verified knowledge. Experimental policies may exist
only in separately declared, immutable, jointly approved experiment
configuration — not per-event tutor direction.

## 5. Learner epistemic autonomy requirements

`LEARNER_EPISTEMIC_AUTONOMY.md` states the invariant in full: educator supplies
information, instruction, observations, demonstrations and feedback; learner
forms, evaluates, revises and justifies its own conclusions. It distinguishes
supplied information, supervised associations, observable evidence,
learner-generated hypotheses/conclusions, independently verified conclusions,
and unresolved/contradictory information. The learner may accept supported
information, question unsupported assertions, maintain uncertainty, request
evidence, detect contradictions, reconsider, reject unsupported corrections,
revise when justified and preserve a supported prior conclusion. These are
architectural requirements; native integration is honestly partial (see
`NATIVE_IMPLEMENTATION_GAPS.md`). No new epistemic engine/reasoning module was
introduced; HRL/Frontier remains the backbone.

## 6. Schema entry points

| Message | Entry point | Root constraint |
|---|---|---|
| Request | `schemas/request_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/requestEnvelope` |
| Response | `schemas/response_envelope.schema.json` | `$ref` → `common.defs.json#/$defs/responseEnvelope` |
| Shared library | `schemas/common.defs.json` | not a message entry point |
| Operation payloads | `schemas/ops/<op>.payload.schema.json` (8 files) | `$ref` → matching payload def |

Exact entry point used per fixture is recorded by the runner; meta-validation
is reported separately from message validation.

## 7. Fixtures and regression coverage

- **Positive (valid) fixtures:** `26` — 9 valid requests (all eight operations;
  query has separate raw and structured requests), 9 valid responses, and 8
  valid operation-payload fixtures. Covers all eight operations and both
  query contracts.
- **Negative fixtures:** `37` — includes all mandatory probes R01–R09 (with
  both empty request and empty response for R01), invalid requests/responses
  covering all eight operations, status-compatibility contradictions,
  conditional payload constraints, raw-vs-structured isolation, tutor policy
  rejection, evaluator score field rejection and required field/pattern
  failures.
- **Probe file mapping:** R01 `request_R01_empty_object.json` +
  `response_R01_empty_object.json`; R02 `request_R02_prohibited_gold_fields.json`;
  R03 `request_R03_unknown_operation.json`;
  R04 `request_R04_raw_query_supplied_interpretation.json`;
  R05 `request_R05_before_after_missing_state.json`;
  R06 `request_R06_paired_annotation_missing.json`;
  R07 `request_R07_feedback_without_valid_target.json`;
  R08 `request_R08_reload_verify_hashes_false.json`;
  R09 `response_R09_accepted_with_protocol_violation.json`.
- **Validation result status:** PENDING owner execution; runner computes
  expected vs actual for every fixture and fails on any unexpected acceptance
  or rejection. Do not treat this report's fixture inventory as a pass result.

## 8. Remaining lifecycle requirements, native gaps and decisions

**Lifecycle (Tier 4, `NOT_RUN — REQUIRES_NATIVE_ADAPTER`):** request/event
idempotency and replay; evidence count arithmetic and referential integrity;
cross-session/cross-arm isolation; state-hash before/after equality; snapshot
identity comparison and atomic cold restore; canonical state serialization;
actual examination read-only enforcement; diagnostic separation; procedural
free-text leakage review; attribution of real native execution vs no execution.
**Native capability gaps (Tier 5 context):** unified adapter/envelope/reset and
baseline manifest; canonical state hash; unified teach/observe/feedback/query/
inspect and item-level evidence ledger; commitment registry and reconsideration
recovery (R12 conflict currently preserves old commitment; 090R1/090R4
references not wired); raw-language front-end (current chain unsupported/
abstain; no mandatory parser dependency allowed); unified multi-learner
isolation and atomic reload; arm scheduler/prerequisite-legal shuffle; frozen
HRL/Frontier integration into the educational loop. Full inventory:
`NATIVE_IMPLEMENTATION_GAPS.md`.
**Outstanding joint decisions:** final protocol/version identity, canonical
state-hash serialization/field set, event/transport identity lifecycle details,
feedback contradiction/reconsideration policy (learner-owned), raw-language
front-end scope (separate future approval), structured-probe metrics and
labels, inspect allow-list union, Arm D/scheduler fairness details, approval of
any adapter/minimal native conformance experiment. See
`JOINT_REVIEW_QUESTIONS.md`.

## 9. Frozen artifact integrity and execution handoff

- Checked read-only: parent DESIGN-B/A hashes, evaluator pinned provenance,
  audits, R169-A/B summaries, R12/R12R1 references and defective NEXUS-156A
  hash. No frozen file edited; no cognitive mechanism changed.
- No native learner execution, adapter, training, inference, examination,
  automatic commit or push occurred.
- **Owner validation command (single line):**

```powershell
& 'D:\Installed Programs\Python314t\python.exe' -u -B .\NEXUS-170-DESIGN-B-R1R1\validate_design.py --out .\NEXUS-170-DESIGN-B-R1R1\runs\design-validation-v1
```

If the folder exists, use `runs\design-validation-v2`. Return
`NEXUS-170-DESIGN-B-R1R1\runs\design-validation-v1\summary.json` and this report.
Validator-only remediation preserves frozen artifacts; no commit/push occurs.

**Stop condition:** the revised contract remains a proposal. Do not implement
the educational adapter, modify TRIL cognitive mechanisms, train/infer or
promote until joint maintainer + independent evaluator review and explicit
approval. `joint_approval: PENDING`; `native_conformance: NOT_RUN`;
`cognitive_evaluation: NOT_RUN`; `training_calls: 0`; `inference_calls: 0`;
`promotion: NONE`.
