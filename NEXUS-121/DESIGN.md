# NEXUS-121 design — acquisition order with library learning

## Question

NEXUS-120 showed that a learned procedure library can solve later tasks that
exceed the base search size limit. NEXUS-121 asks whether the **order** in
which the same eight competencies are acquired changes synthesis success,
library reuse and future acquisition cost.

This is a symbolic bounded investigation inspired by the owner's training-order
principle and the Evilsushione discussion; it does not claim to demonstrate
neural geometric structures.

## Controlled design

Same for every arm:

- tasks: the 8 NEXUS-120 unary tasks;
- base memory: only native `add` prelude and `S`;
- grammar: typed expressions over `a`, constants `0..2`, `S`, `add`, and
  learned unary library calls on `a`, max size 5;
- native execution/verification: `nexus015g.VM`/`Selector`;
- node budget and holdout protocol;
- initial library: empty.

Changed variable: acquisition order only.

Arms:

1. `simple_to_complex` — owner/NEXUS-120 order;
2. `complex_to_simple` — reverse order;
3. `random_1`, `random_2`, `random_3` — three fixed seeded permutations.

Each arm starts with fresh memory/library. A solved task adds its verified
procedure to that arm's library and may be used by later tasks in the same
arm. The library is saved to `arms/<arm>/library.json` and reloaded into fresh
native VM memory to verify persistence and holdout reproduction.

## Metrics

- tasks solved / failed, in acquisition order;
- holdout correctness (scoring only, never used for synthesis);
- search nodes and seconds per task/total;
- number of tasks that reused a previous library procedure;
- final library entries and persistence reload result.

## Limits

- Bounded synthetic domain and small search space; results reflect this
  grammar/budget, not general intelligence.
- `complex_to_simple` may fail early because prerequisite abstractions are not
  yet in the library; that is a meaningful order effect, not a bug.
- Library entries are whole verified task procedures, not full anti-unification.
- No neural weights, no external LLM, no sealed exams; promotion `NONE`.
