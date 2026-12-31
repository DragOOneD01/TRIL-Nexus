# NEXUS-170-DESIGN-B-R1 — Learner Epistemic Autonomy

**Design-only contract invariant.** `execution_scope: DESIGN_ONLY` ·
`joint_approval: PENDING` · `native_conformance: NOT_RUN` ·
`cognitive_evaluation: NOT_RUN` · `training_calls: 0` · `inference_calls: 0` ·
`promotion: NONE`.

## 1. Invariant

> **The educator may provide information, instruction, observations, demonstrations and feedback. The learner remains responsible for forming, evaluating, revising and justifying its own conclusions through its cognitive mechanisms and available evidence.**

The tutor is **not** an epistemic authority whose assertions automatically
become verified knowledge. A correction supplied by the tutor remains supplied
information until the learner evaluates it through its mechanisms and available
evidence.

## 2. Required distinctions

The contract keeps these categories separate in fields, statuses and reporting:

1. **Information supplied by the tutor** — reported assertions, explanations,
   notes and public evidence references; not automatically verified.
2. **Explicit supervised associations** — paired form–meaning teaching with
   labelled `supplied_semantic_annotation`; supervision only, never grounded
   acquisition.
3. **Observable evidence** — public world states, before/after transitions,
   tokens, demonstrations, contextual evidence.
4. **Learner-generated hypotheses** — native HRL/Frontier/R12 hypotheses and
   intermediate work; transient during an episode.
5. **Learner-generated conclusions** — answers/commitments with learner-owned
   `learner_response_id` and `commitment_id`.
6. **Independently verified conclusions** — conclusions supported by available
   legitimate evidence and verified by the learner; evaluator scores
   correctness externally and independently.
7. **Unresolved or contradictory information** — explicit `abstain*`,
   `conflict`, evidence need, contradiction records; never silently fabricated.

## 3. Required learner permissions (architectural requirements)

The learner must be permitted to:

- accept supported information;
- question unsupported assertions;
- maintain uncertainty;
- request additional evidence;
- detect contradictions;
- reconsider previous conclusions;
- reject unsupported corrections;
- revise its conclusions when justified;
- preserve a previous conclusion when the available evidence continues to
  support it.

These are **contractual requirements**, not claims that every corresponding
native capability is already integrated. Existing native limitations must stay
reported honestly (R12 conflict currently records conflict while retaining the
old commitment; explicit `retract` exists; historical 090R1/090R4
reconsideration references are not wired into a unified recovery loop; R169-A
exposed conflict false accepts; raw-language interpretation is unsupported by
the current validated chain). No new epistemic engine, reasoning module or
decision policy is introduced by this task. HRL/Frontier remains the cognitive
backbone.

## 4. Prohibitions on tutor-directed cognitive policy

Tutor-facing requests must not prescribe learner cognitive decisions. Removed
from the contract: `requested_policy` (all values: automatic retraction,
recovery-strategy selection, forced abstention), directive `feedback_kind:
retraction`, and `revision.policy_outcome`. No equivalent field may instruct
the learner to retract automatically, select a recovery strategy, suppress
competing hypotheses, abstain regardless of evidence, accept a correction
without evaluation, or produce a predetermined conclusion.

Feedback may contain only: feedback identity, unambiguous target reference
(evidence or commitment + learner response), feedback type/kind as reported
information, relevant public evidence references, typed public observation,
legitimate explanatory material and note. A note or explanatory text can still
contain directive language in free text; schemas cannot detect that semantic
content, so the learner autonomy invariant governs interpretation and evaluator
content review/tripwires are procedural controls — not schema guarantees.

Experiments may define policies only in separately declared, immutable,
jointly approved experiment configuration; such configuration must not become
a per-event mechanism to direct cognition.

## 5. Examination and evidence access

- The learner receives only raw examination questions, legitimately available
  contextual evidence and previously acquired learner knowledge. Evaluator
  gold/scoring/role assignments/hidden parse structures are prohibited.
- No parser, semantic encoder, lexical matcher, confidence threshold or
  recovery adapter may veto HRL/Frontier access to independently grounded
  evidence; linguistic interpretations remain revisable hypotheses.
- Raw-language examination and structured native probes are separate contracts.
  Raw-language capability remains unsupported/abstain for the current chain and
  is documented as a **current capability limitation, not a permanent
  architectural restriction**. No mandatory parser or front-end dependency is
  encoded in the educational contract.
- The learner may not score its own independent examination; answer production
  is not equated with independent correctness or protocol acceptance.

## 6. Interface responsibility boundary

Adapters may perform representation-preserving serialization and lifecycle
validation only. They must not infer meaning on TRIL's behalf, perform hidden
semantic conversion to compensate for raw-language limits, supply target
hypotheses/role assignments or repair/retract commitments on the learner's
behalf. If native capability is absent or evidence is insufficient, the honest
result is `unsupported`, `abstain_insufficient_evidence`,
`abstain_contradictory_evidence`, `resource_exhausted` or `execution_failure`
as appropriate — never a fabricated verified conclusion.
