# NEXUS-170-DESIGN-B-R1 — Examination Isolation and Result Integrity Contract

**Design only.** `joint_approval: PENDING` · `native_conformance: NOT_RUN` ·
`cognitive_evaluation: NOT_RUN` · `promotion: NONE`.

## 1. Permitted examination inputs

Only raw examination question text (raw-language contract), or explicitly
declared structured inputs for existing native competency probes (structured
diagnostic contract), legitimately available contextual evidence, previously
acquired learner knowledge and native cognitive mechanisms
(L/W/P/C/S/Tier4/R12/HRL/evidence).

Prohibited: gold answers, gold logical forms, supplied semantic interpretations
of examination questions, target role assignments, expected answers,
preconstructed reasoning graphs, structured execution targets derived from
evaluator-only information, hidden task-specific assistance, interface semantic
repair, persistent knowledge modification during standard examination.

Raw-language and structured-probe contracts are mutually exclusive `oneOf`
branches. Structured probes are labelled
`diagnostic_label:"structured_diagnostic_evaluation"` and must never be reported
as raw-language understanding; metrics and denominators remain separate.

## 2. Read-only examination semantics

- `query` responses require
  `examination_mode{is_examination:true, state_mutation_allowed:false}`.
- `queryResponsePayload` requires `read_only_confirmed:true`,
  `state_hash_before`, `state_hash_after`; `inspectResponsePayload` requires
  `state_hash_unchanged:true`.
- **Allowed during examination:** temporary hypotheses, working memory, native
  HRL activations, evidence investigation, temporary bindings, internal
  verification, reconsideration within the current reasoning episode.
- **Forbidden:** persistent acquired-knowledge mutation/journal writes;
  `state_hashes.before == state_hashes.after` is required; any persistent
  mutation is a `protocol_violation`.
- Equality and actual persistence prevention are **lifecycle checks**, not
  JSON Schema proofs. Schema constants are declarations only.

## 3. Evaluator custody and no evaluator cognition

- Independent evaluator owns examination construction, held-out items, gold
  answer keys, scoring/correctness and result interpretation; learner never
  sees gold/scoring; tutor/interface cannot perform cognition for TRIL.
- Gold/evaluator scoring fields are structurally prohibited in learner
  request/response schemas (`additionalProperties:false`; e.g. `score`).
- **Structural rejection of explicit gold fields does not prove detection of
  semantic leakage inside arbitrary free text.** Semantic leakage is a
  procedural/lifecycle evaluator control: content review, tripwires, audit
  logs. Schema validation is not semantic-isolation proof.
- The learner must not score its own independent examination; accepted/answer
  production is not correctness; protocol acceptance is not cognitive
  correctness.
- `inspect` is diagnostic-only, allow-listed, non-mutating and outside learner
  decision inputs; it never exposes weights/gold/scoring internals.

## 4. Status and attribution

Response status matrix (`STATUS_COMPATIBILITY_MATRIX.md`) keeps apart:
answer produced, answer independently scored correct, abstention, unsupported
capability, insufficient evidence, contradictory evidence, resource exhaustion,
execution failure, protocol failure.

Schema enforces core contradictory-combination prohibitions (e.g., accepted
answer + protocol_violation rejected; transport failure cannot be accepted
acquisition; unsupported cannot be verified answer; resource exhaustion cannot
be completed verified conclusion). Attribution of whether real native execution
occurred, exact evidence consumption and read-only state-hash equality require
lifecycle/evaluator logs; schema cannot prove absence of execution.

## 5. Lifecycle/evaluator boundary summary

| Requirement | Schema-enforceable? | Owner |
|---|---|---|
| Closed fields, required fields, types, enums, pattern IDs | Yes | Schema |
| Conditional payload selection by op/query_kind/observation_type/target_type/probe_type | Yes | Schema |
| Paired annotation requirement; no annotation in observations | Yes | Schema |
| Gold/score explicit fields rejected | Yes (explicit fields) | Schema |
| No semantic interpretation fields in raw query | Yes (explicit fields) | Schema |
| Conditional answer/response_text/evidence_need; target refs | Yes | Schema |
| Accepted + protocol violation etc. core status contradictions | Yes | Schema |
| Free-text semantic leakage | No | Evaluator procedural review/tripwires |
| Evidence count arithmetic and referential integrity | No | Lifecycle adapter |
| Session/arm isolation, replay, idempotency | No | Lifecycle adapter |
| State-hash before/after equality, read-only enforcement | No | Lifecycle/evaluator independent check |
| Snapshot identity comparison, atomic cold restore | No | Lifecycle adapter |
| Real native execution attribution | No | Lifecycle/evaluator logs |
| Scoring/correctness and gold custody | No | Independent evaluator |

Tier 4 lifecycle integrity: `NOT_RUN — REQUIRES_NATIVE_ADAPTER`. Tier 5 native
cognitive evaluation: `NOT_RUN — REQUIRES_APPROVED_NATIVE_EXPERIMENT`.
