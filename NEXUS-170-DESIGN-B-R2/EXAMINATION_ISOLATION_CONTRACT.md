# NEXUS-170-DESIGN-B-R2 — Examination Isolation and Result Integrity Contract

**Status:** `PROPOSED_RESOLUTION`; DESIGN ONLY; `joint_approval=PENDING`;
native adapter `NOT_STARTED`; `native_inference=NOT_RUN`;
`independent_cognitive_evaluation=NOT_RUN`; `capability_promotion=NONE`.

## 1. Education vs examination separation

**Education (teach/observe/feedback):** public teaching material, explicit
supervised associations with `supplied_semantic_annotation` (never grounded
knowledge), public observations/demonstrations, educational evidence/challenge
feedback. Educator supplies evidence and opportunities; learner owns
hypotheses, conclusions, uncertainty and reconsideration.

**Raw-language examination:** raw question `text`, permitted observable
context, previously acquired learner knowledge. Prohibited: gold semantic
interpretation, answer key, target role assignments, expected answers,
reasoning graph encoding answer, evaluator-only fields. Raw-language capability
is currently unsupported/abstain; no parser/semantic front-end is introduced to
mask unsupported native cognition; HRL/Frontier access to independently
grounded evidence is never vetoed.

**Structured diagnostic examination:** explicitly declared controlled_tokens/
structure_claim/equivalence probes with
`diagnostic_label="structured_diagnostic_evaluation"`; separate capability
claims, separate metrics and reporting; never reported as raw-language
comprehension. Structured diagnostic success does not establish language
comprehension.

## 2. Read-only persistent state and permitted transient cognition

- Query `mode="evaluation"`, response `examination_mode{is_examination:true,
  state_mutation_allowed:false}`, read-only payload flags; query/inspect
  persistent-state hash before/after must be independently recomputed and
  equal (`tril-state-v1`).
- Persistent learner state (acquired knowledge/commitments/journals/event
  dedup state for new educational events) MUST NOT be mutated by examination;
  any persistent mutation is `protocol_status="protocol_violation"` (not a
  capability failure) and state digest before/after mismatch rejected
  (reference case L08).
- **Permitted transient native reasoning:** temporary hypotheses, working
  memory/temporary bindings, native HRL activations, evidence investigation,
  internal verification, reconsideration within current episode. These are
  excluded from persistent state digest; transient changes alone do not count
  as mutation (reference case L09). Persistent-state integrity checks must not
  prohibit legitimate transient cognition.
- Lifecycle/evaluator independently recompute hashes; schema `const`s are only
  declarations, not proof of immutability.

## 3. Evaluator custody and independence

- Independent evaluator owns examination construction, held-out items, gold
  keys, scoring/independent correctness judgments and custody; learner never
  sees gold/scoring; evaluator never participates in learner decisions and
  does not generate candidate interpretations/repairs for learner.
- Gold/scoring/evaluator-only fields syntactically rejected in learner-visible
  request/response schemas; structural rejection does not detect free-text
  semantic leakage—procedural evaluator content review/custody/tripwires
  required (schema validation is not semantic isolation proof).
- `inspect` is diagnostic-only, allow-listed, non-mutating, outside learner
  decision inputs; no weights/gold/scoring/evaluator internals.
- This design accesses, generates or requests no sealed examination items or
  answer keys. M1 acceptance uses only public synthetic fixtures and
  evaluator-authored public test cases; independent sealed exams remain under
  René's control.

## 4. Status/capability distinction and reporting

Protocol acceptance/completion, capability declaration, cognitive answer,
independent correctness and unsupported/abstain are separate: `accepted` ≠
correct; `unsupported` capability is not execution error; `profile_not_supported`
is protocol negotiation failure; `resource_exhausted`/`execution_failure` are
not completed conclusions. Structured vs raw-language metrics/denominators
separate; zero-denominator rates undefined (`null`), never fabricated 0/1.
Autonomous reconsideration unsupported: manual retraction not reported as
autonomous revision; feedback dispositions/evaluation categories reported
separately (justified revision, justified disagreement, unjustified acceptance,
unjustified persistence, appropriate abstention, unsupported native behavior).
