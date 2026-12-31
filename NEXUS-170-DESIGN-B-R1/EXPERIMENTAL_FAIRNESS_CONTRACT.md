# NEXUS-170-DESIGN-B-R1 — Experimental Fairness Contract

**Design only; no experiment executed.** `execution_scope: DESIGN_ONLY` ·
`joint_approval: PENDING` · `native_conformance: NOT_RUN` ·
`cognitive_evaluation: NOT_RUN` · `training_calls: 0` · `inference_calls: 0` ·
`promotion: NONE`.

## 1. Arms

| Arm | Definition | Honest status note |
|---|---|---|
| **Arm A** | Cumulative education using L→W→P→C→S | Owner-run only; no public native raw-language interface; R169-B current chain unsupported/abstain on raw ASDiv/MAWPS; design only here |
| **Arm B** | Parallel form–meaning education (same total budget; form and meaning offered in parallel) | Design only; matched schedule/prerequisites required |
| **Arm C** | Matched prerequisite-respecting shuffled education | Design only; existing Phase 14B shuffle (seed `20261231`) is unrestricted and NOT verified prerequisite-respecting; a legal constrained schedule must be prepared or mismatch disclosed |
| **Arm D** | No-teaching / no-additional-teaching control: **No additional educational exposure during the experiment.** | Design only; see §3 correction |
| selected-competency ablations | Targeted removal/lesion of a validated competency where justified | Design only; map to stage/evidence tracks; no concealed advantage |

## 2. Separate experimental axes (do not conflate)

1. Educational **order** (curriculum sequence).
2. **Evidence type** (surface observations vs supplied annotation vs interaction feedback).
3. **Supervision** type/availability.
4. **Prerequisite** availability/constraints.
5. **Exposure** (offered/processed/consumed items, repeats).
6. **Resource consumption** (seconds, steps, HRL calls, candidate evaluations, evidence items).

Curriculum stage/order is a teaching-sequence property, separate from evidence
type/availability. Conflating these invalidates causal claims. All compared arms
must begin from equivalent declared baselines unless a difference is explicitly
one controlled experimental variable.

## 3. Corrected Arm D semantics

**Arm D means no additional educational exposure during the experiment.** Arm D
does **not** mean mandatory abstention, artificial removal of existing
knowledge, disabling existing cognitive competencies, or forced incorrect
responses. The learner is allowed to answer using legitimately available
baseline knowledge and existing cognitive mechanisms. A correct answer from
Arm D is valid evidence of pre-existing capability, not a leak or failure of
the control. No control wording may expect forced `abstain`/`unsupported`/empty
results; such outcomes are reported only if honestly produced by the learner's
native state. The parent `MINIMAL_NATIVE_CONFORMANCE_PLAN` no-teaching wording
that implied abstention/unsupported/empty is corrected here.

## 4. Phase 14B public COGS 280-example pilot status

Per evaluator Phase 14C review and `phase14b-reference/README.md`: 280 items =
40 × 7 competency groups (`W1_intransitive`, `C2_transitive`, `C2_ditransitive`,
`C2_passive`, `C1_pp_relation`, `C2_embedded_clause`, `Q2_quantification`), COGS
train/dev at commit `165a7b66` (MIT), observable surface sentence + supplied
COGS LF tagged `supplied_semantic_annotation`.

It is:
- **supervised form–meaning material** (semantic parsing), not grounded world
  interaction;
- **not** a complete L→W→P→C→S curriculum;
- **not** evidence of native TRIL learning (no native adapter run; mock
  transport is test-only);
- **not** a verified prerequisite-respecting shuffled curriculum (existing test
  compares atom list with itself; shuffle is unrestricted);
- **not** a claim that supplied annotations teach grounded semantics.

## 5. Matched comparison requirements

- Same offered evidence multiset where comparison requires; record
  offered/processed/consumed/rejected at item level with reasons; repeated
  exposure/duplicates counted.
- Matched resource budgets: same seed pair, item counts, query chars, wall
  seconds, steps, HRL calls, candidate evaluations, evidence items; record
  actual resource consumption, not only caps.
- Paired seeds; pre-registered exclusions/baselines; no adaptation to receiver
  after seeing held-out exam.
- Prerequisites: if a legal prerequisite-respecting matched shuffle cannot be
  constructed, disclose unavoidable mismatch; do not structurally favor the
  cumulative arm or hide differences.
- Retention: fresh held-out items and re-probe after N intervening episodes and
  cold restart (identity-verified save/reload, manifest required, no bypass).
- Contradictory feedback: report revision events that change contradicted
  mapping without destroying unrelated knowledge; current R12 cannot guarantee
  this (conflict preserves old commitment) and must be reported honestly.
- Evaluator retains custody of examination items/gold keys; learner never sees
  gold/scoring; evaluator verifies identity/isolation hashes.

## 6. Reporting obligations

Report protocol-integrity verdict separately from cognition verdict; report
end-to-end accuracy = correct / all supported items, answered-only accuracy =
correct / answered supported items, coverage = answered supported / all
supported, plus abstentions/unsupported/errors and negative-control
false-accept/justified-rejection rates with denominators (zero denominator
rates undefined). Report offered vs consumed evidence, effective exposure,
resource use, and all unavoidable arm mismatches. Raw-language vs structured
native probe results must have separate metrics and denominators and must never
be combined into a raw-language claim. No built-in advantage or bespoke learner
to satisfy conformance; no change favoring the cumulative hypothesis.
