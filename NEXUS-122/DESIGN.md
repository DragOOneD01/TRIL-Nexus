# NEXUS-122 design — whole-root procedure library order experiment

## Motivation

NEXUS-121 established, on the 8 NEXUS-120 tasks, that acquisition order changes
how effectively a whole-root procedure library supports later synthesis:
`simple_to_complex` solved 8/8 with 162 search nodes, `complex_to_simple`
solved 5/8 with 1270 nodes, and random orders produced intermediate outcomes.
NEXUS-122 tests whether this result survives a larger task family and more
random orders while keeping the same mechanism.

The failed/alternative abstraction branch NEXUS-121R1/R2 is not modified.
NEXUS-122 returns to the whole-root library design.

## Controlled design

Same for every arm:

- base memory: only native `add` prelude and built-in `S`;
- typed grammar: leaves `a`, constants `0..2`, learned unary library calls on
  `a`; unary `S`; binary `add`; max expression size 5;
- native execution/verification: `nexus015g.VM`/`Selector` through frozen
  NEXUS-120 primitives;
- node budget and visible/holdout separation;
- initial library empty;
- 16 affine unary tasks with visible inputs `0..4` and holdout inputs `5..8`.

Changed variable: acquisition order only.

Arms:

1. `simple_to_complex` — fixed prerequisite-friendly order;
2. `complex_to_simple` — reverse order;
3. `random_1`..`random_5` — five pre-registered seeded permutations.

Each arm starts with fresh memory/library. A solved task adds its complete
verified procedure as `learned_<task_id>(a)`. Later tasks can call and compose
those entries within the size-5 grammar. Libraries are isolated per arm and
saved to `arms/<arm>/library.json`.

## Metrics

- tasks solved / failed and holdout correctness;
- search nodes and seconds per task/total;
- number of tasks that reused a previous library procedure;
- final library entries and which entries themselves used earlier procedures;
- persistence checks: saved/reloaded names, entry outputs on sample inputs
  `0..3`, and solved-task visible/holdout reproduction.

## Limits

- bounded synthetic affine domain; not general program synthesis;
- whole-root entries are complete task procedures, not shared-subexpression
  abstractions or full anti-unification;
- extra library calls enlarge the grammar, so node counts must be interpreted
  with the task order and library state;
- no neural weights, no external LLM, no sealed exam; promotion `NONE`.
