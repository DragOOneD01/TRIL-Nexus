# NEXUS-123 design — deferred competency acquisition

## Question

NEXUS-122 demonstrated a strong acquisition-order effect: with the same
whole-root library mechanism and the same 16 affine tasks, `simple_to_complex`
solved 16/16 while `complex_to_simple` solved only 6/16 (and random orders
10–14/16). NEXUS-123 tests whether unresolved tasks can be recovered later,
after the library has grown through the simple tasks, without changing the
grammar, search size limit or task set.

This is not autonomous prerequisite discovery: the pending list is maintained
by the runtime and retried deterministically. It tests deferred reconsideration
and recovery, not semantic analogy.

## Protocol

### Phase 1 — initial acquisition

For each task in the arm order:

- search visible examples with current whole-root library;
- if found, verify holdout only for scoring and add the complete expression as
  `learned_<task_id>(a)`;
- if not found, retain the task in `pending` in original order.

This phase is the NEXUS-122 acquisition pass.

### Phase 2 — deferred recovery

While `pending` is non-empty and recovery sweeps < `len(TASKS)`:

1. snapshot current library size;
2. for each pending task in original order, retry synthesis on visible examples
   with the current library;
3. on success, score holdout, add the verified procedure to the library and
   remove the task from pending;
4. after the sweep, continue to another sweep only if the library grew; if a
   sweep adds no procedure, stop.

Recovery is deterministic and bounded: each productive sweep adds at least one
whole-root procedure, and at most 16 tasks exist.

## Metrics and controls

- initial solved / recovered / final solved;
- initial failed and recovered task lists;
- initial nodes/seconds, recovery nodes/seconds, total nodes/seconds;
- recovery sweeps, stop reason, per-task attempts and recovery trace;
- final holdout results, final reused-task count, final library;
- persistence of saved/reloaded library entries and final solved tasks.

Comparisons are against the frozen NEXUS-122 initial-phase numbers; phase 1 is
recorded separately so any drift is visible.

## Expected result

`complex_to_simple` should retain 10 pending tasks after phase 1, then recover
them with the 6 simple procedures already in the library (e.g.,
`triple_plus_one=S(triple)`, `four_x=add(double,double)`,
`five_x=add(double,triple)`), likely reaching 16/16. The important result is not
only final coverage but the total retry cost and whether order dependence moves
from final score to search cost.

## Limits

- whole-root library entries are complete procedures, not abstractions;
- holdout is scoring-only and never used to choose retries;
- no grammar expansion, no extra solver, no neural weights, no external LLM;
- synthetic bounded affine domain; not general program synthesis or autonomous
  competence discovery; promotion remains `NONE`.
