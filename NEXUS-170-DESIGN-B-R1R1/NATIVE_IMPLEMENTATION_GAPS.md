# NEXUS-170-DESIGN-B-R1 — Native Implementation Gaps and Requirement Classification

**Design only; no implementation authorized.** `joint_approval: PENDING` ·
`native_conformance: NOT_RUN` · `cognitive_evaluation: NOT_RUN` ·
`promotion: NONE`.

## 1. Requirement classification rubric (task section 14)

- **Existing validated native capability** — exact validated component
  callable/behavior exists under frozen evidence.
- **Existing bounded capability** — native callable exists but bounded/partial
  or with experimentally demonstrated limits.
- **Missing integration** — components exist but no unified path/envelope/
  adapter; needs future approval.
- **Missing native capability** — no validated native mechanism currently
  provides the requirement.
- **Protocol-only requirement** — transport/envelope/idempotency/validation
  contract; no cognitive mechanism needed.
- **Evaluator responsibility** — independent evaluator custody/scoring/review.

## 2. Gap inventory

| Gap ID | Requirement / gap | Classification | Native evidence / current status | Required future work |
|---|---|---|---|---|
| G01 | Unified protocol adapter/envelopes/validators | Missing integration | component callables only; evaluator mock transport is test-only, not learner | Implement approved adapter + schema/lifecycle validator after joint approval |
| G02 | Reset/baseline declaration | Missing integration / Missing native capability | fresh constructors/load exist; no dedicated reset/baseline API | baseline manifest + fresh/declared reset; verify identity/core hash |
| G03 | Unified teach orchestration | Missing integration | L/W/P/C/S/Tier4 teach callables validated at component level; no unified envelope | Map joint teach items to native stage calls; COGS raw text/LF→native lesson mapping missing |
| G04 | Raw-English language interface | Missing native capability (current limitation) | no parser/extractor/front-end in validated chain; R169-B current chain unsupported/abstain on raw-language tasks; R12/L/W/P/C/S need explicit tokens/structures/observations | Keep raw language honestly unsupported/abstain unless separately approved front-end experiment; no hidden parser; do not encode mandatory parser dependency |
| G05 | Text-only observe | Missing native capability / Missing integration | evaluator draft passes surface text; R12 needs public tokens + before/after or single state; no semantic conversion allowed | Mark `surface_text` unsupported/abstain for current chain; adapter must not fabricate structured state |
| G06 | Commitment registry / commitment-linked feedback | Missing integration / Missing native capability | R12 conflict records conflict but retains old commitment; R169-A exposed 4 false accepts; explicit `retract` exists; 090R1/090R4 historical reconsideration references separate, not wired | Future approved commitment IDs, conflict/reconsideration policy registration and recovery lifecycle; no new policy by tutor |
| G07 | Evidence accounting ledger | Missing integration | no unified item-level offered/processed/consumed/rejected ledger; R12/stage journals only | adapter evidence registry + rejection reasons + duplicate/contradiction/unsupported accounting |
| G08 | Canonical state hash / baseline manifest | Missing native capability | per-stage journals/versioned files; no canonical global state hash/baseline manifest | jointly define canonical deterministic serialization/state hash; implement manifest and verification |
| G09 | Atomic save/reload / snapshot identity | Missing integration / Missing native capability | per-component save/load and R12R1 cold child validated; no unified manifest/atomic multi-journal/identity enforcement | snapshot identity (full tuple, seed, core) + fail-closed reload; no hash-verification bypass |
| G10 | Multi-learner/session/arm isolation | Missing integration / Missing native capability | per-runtime/journal/run-folder isolation only; HRL checkpoints frozen read-only; no unified isolation manager | explicit namespace/isolation + cross-arm/cross-session reference/state leak tests |
| G11 | Read-only examination enforcement | Missing integration | native query APIs not wrapped; no exam flag/state-hash enforcement process | approved isolated process/wrapper + before/after persistent-state hash equality; allow transient cognition |
| G12 | Inspect diagnostic-only allow-list | Missing integration | journal()/introspection exists; no inspect API | allow-list serialization/redaction; diagnostic outside learner decisions; no weights/gold |
| G13 | Status taxonomy mapping | Protocol-only requirement / Missing integration | schema and status matrix exist in contract; no runtime mapping | implement status projection/attribution and tests; accepted ≠ correct |
| G14 | HRL/Frontier integration in educational loop | Existing validated capability (frozen selection/checkpoints) + Missing integration | frozen HRL selectors/checkpoints verified; R12R1 uses HRL for candidate-local selection; not wired into educational loop/090R1/090R4 | Preserve HRL/Frontier access and call accounting; no parser/semantic veto; no overclaim of causal language gains |
| G15 | Experimental arm scheduler/fairness | Missing integration / Missing native capability | design only; COGS 280 supervised form–meaning pilot; unrestricted shuffle not prerequisite-verified; no native run | arm-neutral scheduler, exposure/resource accounting, paired seeds, legal constrained shuffle, retention, Arm D baseline-answer semantics |
| G16 | Historical NEXUS-156A defect | Existing bounded historical artifact / excluded | `NEXUS-156A/synthesis156a.py` fails AST parse (`unmatched ')'` around line 356); hash-pinned, excluded from functional dependency | Future implementation needing pattern must create a fresh corrected versioned file + AST/selfcheck; never edit/import old source |
| G17 | Conformance separation | Evaluator responsibility / Protocol-only | evaluator Tier 3 learner-integrity SKIPPED; mock proves protocol mechanics only | actual native conformance only after approved adapter; report protocol vs cognitive separately; Tier 4/5 NOT_RUN |
| G18 | Schema-vs-lifecycle/semantic verification | Evaluator responsibility | JSON Schema validates structure/limited conditionals; cannot prove free-text semantic leakage, count arithmetic, isolation, hash equality, atomicity, execution attribution | lifecycle/evaluator procedural controls, logs, independently owned scoring/custody |

## 3. Domain requirement mapping (section 14 focus)

| Requirement area | Classification | Evidence / limitation |
|---|---|---|
| HRL/Frontier access | Existing validated capability (frozen); Missing integration into educational loop | frozen selectors/checkpoints; must remain cognitive backbone; no semantic veto |
| L→W→P→C→S competency reuse | Existing validated capability at component level; Missing integration | validated stages/Tier4; unified teach/query adapter absent |
| R12/R12R1 discovery | Existing bounded capability | bounded single-frame discovery/observation; R12R1 cold child precedent; no arbitrary multi-event acquisition |
| Existing contradiction/retraction | Existing bounded capability | `observe_acquire` conflict records but retains old commitment; `retract` explicit; R169-A false accepts |
| Historical reconsideration (090R1/090R4) | Existing bounded capability/reference, Missing integration | separate references not wired into R12/recovery loop; no unified policy |
| Native memory persistence | Existing validated capability at component level; Missing integration | per-stage journal/save/load + R12 cold child; no unified atomic manifest/canonical state hash |
| Unsupported raw-language examination | Missing native capability (current) | R169-B current chain FAIL/unsupported/abstain; R12 needs structured observations; raw-language limitation not permanent architecture ban |
| Independent evaluator custody/scoring | Evaluator responsibility | gold keys, held-out items, correctness scoring, content review/tripwires outside learner runtime |

## 4. Honesty statement

No missing native capability was repaired in this contract-only task. The R1
schemas and fixtures validate message structure and limited conditionals; they
do not prove cognitive competence, native conformance, semantic isolation or
absence of leakage. Tier 4 lifecycle integrity and Tier 5 cognitive evaluation
remain `NOT_RUN`. No training/inference occurred (`training_calls: 0`,
`inference_calls: 0`). No new epistemic engine, parser, hidden solver or policy
was introduced. `promotion: NONE`.
