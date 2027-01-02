# NEXUS-173-C-R2 — Complete A–F Comparison Protocol

**Status:** protocol prepared; new R2 runtime execution `NOT_RUN`; existing `comparison-ABDEF-v1.json` omits C and is therefore partial.

## 1. Objective

Prepare a complete matched comparison of:

- **A** — frozen native baseline (R12 observe_acquire path only; no reconsideration policy);
- **B** — no-reconsideration baseline (conflicts recorded; old commitment persists);
- **C** — native reconsideration with frozen HRL/Frontier;
- **D** — native reconsideration without HRL selection (ties abstain);
- **E** — evaluator-side classical belief-revision/truth-maintenance reference;
- **F** — no-conflict-trigger control;
- **E** is never passed into or imported by the native learner runtime.

## 2. Matched public inputs

All native controls receive the same public `dev_public_case.json`:

- identical bootstrap public experience(s);
- identical ordered public observations (including different-context observation);
- identical public queries;
- same runtime version and public corroboration parameter (default 2);
- same device/seed settings where applicable.

Control E is evaluator-side: it receives the same public observations and, for fair comparison, only the public bootstrap-derived prior schema/context (via `decision_comparison.run_comparison`). It does not receive hidden native state, learner provenance, evaluator answers or sealed material.

## 3. Unavoidable representation differences (documented, not hidden)

- A/B/F do not run the reconsideration policy; they produce no reconsideration decision/provenance (`final_outcome=null`). Their commitment state must be compared through recorded query responses/responses and status, not invented decision provenance.
- C has frozen HRL/Frontier planner/selector traces and checkpoint calls; D has HRL disabled; E has no native learner state/provenance and uses classical truth-maintenance bookkeeping.
- E treats the prior schema as given and counts listed observations; native reconsideration may count the public bootstrap experience as an applicable evidence item. This can change support/contradiction counts and must be reported as an evidence-accounting/representation difference.
- Timing/instrumentation effort differs by mechanism and is noisy; it is recorded separately and not treated as cognitive difference.
- Different trace formats are not by themselves cognitive mechanism differences.

## 4. Comparison fields

`agreement_analysis.py` collects for each control A–F:

- final decision/outcome;
- commitment changes and post-run queries/commitment state where available;
- evidence considered, supporting/contradictory, acceptance/exclusion and reasons;
- alternatives generated/evaluated (signatures/counts);
- verification operations/results;
- cognitive operations/operation trace where available;
- actual HRL/Frontier participation (enabled/status/called/calls delta/selection/planner traces/causal status);
- deterministic policy participation;
- structured justification summary (where native provenance exists);
- remaining uncertainty/evidence need;
- computational effort/instrumentation timing, marked separately.

## 5. Execution and completion indicators

Stage 2 command runs the preserved NEXUS-173-C comparison CLI for controls `A,B,C,D,E,F` with the torch venv and frozen checkpoints, then R2 `agreement_analysis.py`. See `RUN_INSTRUCTIONS.md`.

Completion requires:

- comparison JSON exists and parses;
- requested controls include all six;
- execution status `COMPLETED` for A, B, C, D, E, F;
- control C actual HRL status/participation recorded (no silent fallback presented as HRL);
- decision-level analysis artifact exists and parses.

Failure indicators:

- C missing or error (including missing torch/checkpoints fail-closed);
- any control audit status not `COMPLETED`;
- analyzer failure or missing artifact;
- any attempt to overwrite existing `comparison-ABDEF-v1.json`.

Existing `comparison-ABDEF-v1.json` remains immutable and is not allowed to satisfy the C-inclusion completion condition.

## 6. Interpretation rules

- Do not assume C, D and E use different cognitive mechanisms merely because labels/traces differ.
- Do not classify mechanisms as equivalent solely because final decisions agree.
- Report multiple supported explanations simultaneously and distinguish observed agreement from isolated-intervention causal equivalence.
- No HRL superiority claim is made or required.
