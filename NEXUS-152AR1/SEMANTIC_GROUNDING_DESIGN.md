# NEXUS-152A — Semantic grounding design (read-only, pre-implementation)

Status: **DESIGN ONLY / IMPLEMENTED_NOT_RUN**. No model training, no threshold
change, no core modification, no benchmark fitting. `promotion = NONE`.

## 1. Problem to solve

NEXUS-151A audit showed that structural + executable validity is not semantic
justification: 30/50 GSM8K diagnostic cases were accepted, only 1 correct; 29
wrong were accepted by structural slot predicates. The certification path used
no HRL Binding/Frontier, no evidence acquisition, no epistemic/runtime revision
and no native hypothesis justification.

Target: a program may become a certified answer only when there is an explicit
evidence-grounded justification connecting the question's semantics (entities,
quantities, roles, relations, goal) to the candidate program. Arithmetic
execution and persistence remain necessary but not sufficient.

## 2. Proposal vs justification vs execution (three separated layers)

1. **Neural/proposal layer** (existing slot/char model, beam, planner):
   produces candidate hypotheses/programs. It has no authority to certify an
   answer. It preserves the original utterance and all candidates/traces.
2. **Semantic grounding / justification layer** (new, to be designed/audited):
   extracts/links evidence from the question and records whether each program
   operation, operand, role and goal is supported. Reuses existing TRIL
   competencies where interfaces permit; reports missing evidence precisely.
3. **Execution/verification/persistence layer** (existing native arithmetic /
   stepwise planner / provenance journal): executes only justified programs,
   checks arithmetic/native agreement, records rollback/provenance. It cannot
   upgrade an unjustified program to justified.

HRL/Frontier remains cognitive authority for evidence/hypothesis adjudication
(not classical BFS reachability); every linguistic interpretation remains a
revisable hypothesis. Native verification/evidence wins over confidence.

## 3. Evidence schema (versioned interface proposal)

All fields must be explicit, JSON-serializable, provenance-tracked and free of
evaluator gold/answer leakage.

- `evidence_graph`: id + `case_id` + source utterance hash + original utterance.
- `evidence_item`:
  - `evidence_id` (stable local id);
  - `kind`: `entity` | `quantity` | `relation` | `goal` | `distractor` |
    `assumption` | `conflict`;
  - `surface`: exact span/tokens from the utterance;
  - `value`: normalized quantity/value (int/Fraction/string) or entity/relation
    label;
  - `role`: optional role label (e.g., initial, change, group, total, part,
    whole, remaining, target, object, agent, comparison);
  - `provenance`: source (`utterance_span`, `curriculum_rule`? no hidden rule:
    only explicit utterance evidence or declared assumption), derivation, hash;
  - `status`: `asserted` | `derived` | `withdrawn` | `conflicted`;
  - `supports`: list of relation/rule ids supported by this item.
- `goal_spec`: evidence ids of the asked target and required output unit/kind.
- `candidate_program`: tokens + bound AST + `link_map` mapping each AST node /
  operand leaf to evidence ids or `assumption` ids.
- `evidence_need`: list of precise missing items/roles/relations produced when
  evidence is absent or conflicting; must name what would resolve the gap.
- `justification_record`: candidate id, program hash, `support_status`
  (`justified` | `insufficient_evidence` | `unjustified` | `conflict`),
  predicate results, evidence links, unresolved gaps, provenance.
- `confidence` is diagnostic only; never a substitute for support status.

## 4. Semantic justification predicates (proposed, preregistered)

A candidate program is `justified` only if ALL applicable predicates hold:

- **J1 Quantity grounding**: every numeric operand/slot resolves to an
  asserted/derived quantity evidence item with matching value and source span
  (fraction whole-reuse must explicitly view the alias as one whole evidence).
- **J2 Operation/relation support**: every operation node is supported by an
  evidence relation (or an explicit derived relation with provenance and
  supporting evidence chain). No unsupported operation is allowed.
- **J3 Role/entity binding**: each operand is bound to the evidence role/entity
  required by its operation and by the question (e.g., initial vs change vs
  group/total vs goal); swapped/ignored roles fail.
- **J4 Goal correspondence**: the produced output/target matches the
  goal_spec (what is asked, unit/kind, remaining/total/etc.), not merely some
  computable number.
- **J5 Distractor handling**: unused quantities are allowed only if marked
  `distractor`/not referenced by the supported relation chain; silently
  ignoring an unclassified quantity is insufficient.
- **J6 Conflict/insufficiency**: conflicting, ambiguous, or missing evidence
  => `insufficient_evidence`/`conflict` with active `evidence_need`; abstain
  (never fabricate). Multiple unsupported interpretations remain candidate
  hypotheses, not answers.
- **J7 Structural/execution checks**: covered structure, valid slots/range,
  fraction invariants, stepwise arithmetic and native agreement are necessary
  preconditions, not certification. Confidence threshold can only add
  caution, never authorize an unsupported program.
- **J8 Traceability/revisability**: justification record persisted with hashes;
  new contradicting evidence can withdraw an assumption/premise and cascade
  to dependent claims; unrelated verified procedures remain preserved.

Statuses: `JUSTIFIED`, `INSUFFICIENT_EVIDENCE`, `UNJUSTIFIED`, `EXECUTION_FAILED`,
`CONFLICT`. Answers allowed only for `JUSTIFIED` + native execution agreement.

## 5. What to reuse / audit (do not assume)

Candidate existing interfaces (must be inspected statically/behaviorally before
reuse; inventory generated by `inventory152a.py`):

- HRL/Frontier: `FrozenFrontierEngine`, `nexus021r1.Composer`/`graph`,
  `nexus039_frontier_core` — use for evidence/hypothesis adjudication only if
  it beats deterministic reference on a non-reachability task; BFS is baseline;
- Binding/quantitative grounding: `NEXUS-078/native.py`, `NEXUS-079/address.py`,
  `NEXUS-080-C-R2/cognition.py`, `NEXUS-086R1/quant086.py`/`native086.py`;
- Evidence needs/integrity: `NEXUS-147B-1/evidence_planning147b.py`,
  `evidence_integrity147b.py`;
- Semantic/acquisition probes: NEXUS-141/142R2/143R1/144A/145B-R1;
- Reinterpretation/revision: NEXUS-090R1/access090r1.py, NEXUS-090R3/
  runtime090r3.py (audit what is native vs external harness);
- Abstention: NEXUS-149D/active_abstention149d.py (schema/cues);
- Planner/rollback/recovery: NEXUS-150/planner150.py, NEXUS-151/
  slot_runtime151.py;
- Arithmetic/VM/persistence: `math_runtime149b`, `nexus015g`/native core.

Explicit non-assumptions from René's independent evaluation (old snapshot):
native `nexus015g` has no induction/revision in tested probes; upstream 120–128
and 136R4–143R1 hypothesis generation was external Python; learned Frontier is
computationally dominated by BFS on reachability and capped at 16 nodes.
Reuse must be verified on our current repository, not inferred from reports.

## 6. External methods from René's repository (separate track)

- **Stitch / cvc5** are external symbolic tools (licenses: Stitch MIT, cvc5
  BSD-3; verify exact versions/license lines before use). Use only as
  offline/Academy baselines or explicit tools: they synthesize/abstractize
  from a formal specification; they do not decide whether the specification
  matches natural-language evidence. Do not place as hidden runtime solver.
- **Adaptive utility selection** (René Phase 9): track real past utility to
  avoid library-growth slowdown and random-selection failure; test on unseen
  tasks; spec-conditioned selection remains open.
- **Dependency-aware revision/TMS**: prototype at orchestration level with
  archived retractions/cascade; clearly label native vs orchestration; do not
  claim native revision without implementation in the VM/store.
- **Interaction environment** (MiniGrid-style): observations only, no hidden
  targets; causal transfer test (remove acquired competency -> degradation).

## 7. Acceptance for a future NEXUS-152B pilot (not implemented here)

- Evaluate on a fresh **unobserved independent** set (NOT the exposed 50 GSM8K
  diagnostic; official test remains sealed).
- Contrast set of structurally valid/executable but semantically unjustified
  programs must be rejected/abstained (false-accept target 0; report all).
- Justified programs must be accepted when execution/native agreement holds.
- Report separately: justified-correct answers, unjustified-executable false
  accepts, insufficient-evidence active abstentions with `evidence_need`,
  passive abstentions, wrong answers; retention of prior independent
  competencies >=0.80; discipline probes zero false accepts; historical
  integrity unchanged.
- No external LLM, no internet oracle at runtime, no benchmark-specific rules,
  no gold leakage; `promotion = NONE` pending human semantic audit.
