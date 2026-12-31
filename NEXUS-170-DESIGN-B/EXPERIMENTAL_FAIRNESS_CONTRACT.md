# NEXUS-170-DESIGN-B — Experimental Fairness Contract (PROPOSED)

**Design only; no experiment executed; `promotion=NONE`.**

## 1. Arms

| Arm | Definition | Current status / honest note |
|---|---|---|
| A | Cumulative education using L→W→P→C→S | Owner-run only; no public native raw-language interface; R169-B current chain unsupported/abstain on raw ASDiv/MAWPS |
| B | Parallel form–meaning education (same total budget; form and meaning offered in parallel) | Design only; requires matched schedule/prerequisites |
| C | Matched shuffled-order control where prerequisite constraints permit (seed 20261231 in Phase 14B pilot) | Pilot multiset/exposure verified 280/280; existing shuffle is unrestricted, NOT verified prerequisite-respecting; legal constrained schedule to be prepared |
| D | No-teaching control: query-only, zero exposure | Design only |
| selected-competency ablations | Targeted removal/lesion of a validated competency where justified | Design only; map to stage/evidence tracks; no concealed advantage |

## 2. Separate experimental axes

Do not conflate: (1) educational **order**; (2) **evidence type**
(observable/surface vs supplied annotation vs interaction feedback);
(3) **supervision availability**; (4) **prerequisite availability**;
(5) **exposure**; (6) **resource consumption**. Curriculum stage/order is a
teaching-sequence property, separate from evidence type/availability.
Conflating them invalidates causal claims.

## 3. Public COGS 280-example pilot status

Per Phase 14C review and `phase14b-reference/README.md`: 280 items = 40 × 7
competency groups (W1_intransitive, C2_transitive, C2_ditransitive, C2_passive,
C1_pp_relation, C2_embedded_clause, Q2_quantification), COGS train/dev @
`165a7b66` MIT, observable surface sentence + supplied COGS LF tagged
`supplied_semantic_annotation`. It is:

- **supervised form–meaning material** (semantic parsing), not grounded world
  interaction;
- **not** a complete L→W→P→C→S curriculum;
- **not** evidence of native TRIL learning (no native adapter run; mock
  transport is test-only);
- **not** a verified prerequisite-respecting shuffled curriculum (review
  correction: test 6 compares atom list with itself; existing shuffle
  unrestricted);
- **not** a claim that annotations teach grounded semantics.

## 4. Matched comparison requirements

- Same offered evidence multiset where comparison requires it; record
  offered/processed/consumed/rejected at item level with reasons; repeated
  exposure/duplicates counted explicitly.
- Matched resource budgets: same seed pair, item counts, query chars, wall
  seconds, steps, HRL calls, candidate evaluations, evidence items; record
  actual consumption, not only caps.
- Paired seeds and pre-registered exclusions/baselines; no adaptation to
  receiver after seeing held-out exam.
- Prerequisite constraints: if a legal prerequisite-respecting matched shuffle
  cannot be constructed, disclose unavoidable mismatch; do not structurally
  favor cumulative arm or hide differences.
- Retention: fresh held-out items + re-probe after N intervening episodes and
  cold restart (identity-verified save/reload).
- Contradictory feedback: report revision events that change contradicted
  mapping without destroying unrelated knowledge; current R12 cannot guarantee
  this (conflict preserves old commitment).
- Evaluator retains custody of examination items/answer keys; learner never
  sees gold/scoring; evaluator verifies identity/isolation hashes.

## 5. Reporting obligations

Report protocol-integrity verdict separately from cognition verdict; report
end-to-end accuracy = correct / all supported items, answered-only accuracy =
correct / answered supported items, coverage = answered supported / all
supported, plus abstentions/unsupported/errors and negative-control
false-accept/justified-rejection rates with denominators; zero denominator
rates undefined. Record offered vs consumed evidence, effective exposure,
resource use, and all unavoidable arm mismatches. No built-in advantage or
bespoke learner to satisfy conformance.
