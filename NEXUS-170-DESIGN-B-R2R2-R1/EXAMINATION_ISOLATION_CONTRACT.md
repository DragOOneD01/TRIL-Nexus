# NEXUS-170-DESIGN-B-R2R2-R1 — Examination Isolation and Result Integrity Contract

**Status:** `PROPOSED_RESOLUTION`; DESIGN ONLY; `joint_approval=PENDING`;
`native_adapter_authorization=NOT_GRANTED`; native adapter `NOT_STARTED`;
`native_inference=NOT_RUN`; `independent_cognitive_evaluation=NOT_RUN`;
`capability_promotion=NONE`.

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

## 2. Read-only persistent cognitive state, separate administrative state and permitted transient cognition

- Query `mode="evaluation"`, response `examination_mode{is_examination:true,
  state_mutation_allowed:false}`, read-only payload flags; persistent
  **cognitive-content** state hash (`tril-state-v1`, content only; excludes
  ownership tuple/session/admin/evaluator/transient fields) before/after must
  be independently recomputed and equal. Ownership scope and snapshot/session
  identity are verified separately; examination admin records may change
  `tril-admin-state-v1` without changing `tril-state-v1` (D08).
- **Persistent cognitive learner state** (acquired knowledge/commitments/
  evidence associations/persistent educational memory) MUST NOT be mutated by
  examination; any persistent cognitive mutation is
  `protocol_status="protocol_violation"` (not a capability failure) and state
  digest before/after mismatch rejected (legacy case L08; R2R1 S02).
- **Administrative protocol state** (request correlation, replay protection,
  event-deduplication records, transport bookkeeping, lifecycle transaction
  metadata) **may legitimately change during an examination query**, e.g., to
  record the read-only query/replay entry. Such changes are explicitly
  accounted for in the separate `tril-admin-state-v1` digest / admin ledger;
  they do not change persistent cognitive knowledge and are explicitly reported
  as administrative changes (S01/S05). Administrative state must not become a
  hidden source of educational knowledge: it is never supplied to learner
  inference/evidence mechanisms; using it as evidence is rejected (S05).
- **Permitted transient native reasoning:** temporary hypotheses, working
  memory/temporary bindings, native HRL activations, evidence investigation,
  internal verification, reconsideration within current episode. These are
  excluded from persistent state/admin/evaluator digests; transient changes
  alone do not count as persistent mutation (legacy L09; R2R1 S01/S03).
  Persistent-state immutability checks must not prohibit legitimate transient
  cognition.
- Lifecycle/evaluator independently recompute hashes; schema `const`s are only
  declarations, not proof of immutability. Separate digest scopes prevent
  administrative bookkeeping or transient reasoning from being mistaken for
  learned knowledge.

## 3. Evaluator custody and independence

- Independent evaluator owns examination construction, held-out items, gold
  keys, scoring/independent correctness judgments and custody; learner never
  sees gold/scoring or evaluator-owned state; evaluator never participates in
  learner decisions and does not generate candidate interpretations/repairs
  for learner. Learner access to evaluator-owned state is prohibited; learner
  mutation of evaluator state is prohibited (S04/S06).
- Gold/scoring/evaluator-only fields syntactically rejected in learner-visible
  request/response schemas; structural rejection does not detect free-text
  semantic leakage—procedural evaluator content review/custody/tripwires
  required (schema validation is not semantic isolation proof). Evaluator-owned
  examination logs/scoring are not in learner snapshot inventory and cannot be
  restored into learner state (manifest case M14).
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
