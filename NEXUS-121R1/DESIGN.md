# NEXUS-121R1 design — order effect with shared-subexpression abstractions

## Question

NEXUS-121 showed that acquisition order matters when the library stores whole
solved task procedures. NEXUS-121R1 asks the same order question with a library
that stores **shared subprogram abstractions** extracted from multiple solved
tasks, rather than whole-root task answers.

This is a bounded symbolic investigation; it does not claim neural geometric
structures, general program synthesis, or DreamCoder-scale library learning.

## Controlled design

Same for every arm:

- tasks: the frozen 8 NEXUS-120 unary tasks, with visible examples for synthesis
  and holdout examples for scoring only;
- base memory: only the native `add` prelude and built-in `S`;
- grammar: typed expressions over `a`, constants `0..2`, `S`, `add`, and
  learned unary abstractions applied to `a`, max expression size 5;
- native execution/verification: `nexus015g.VM`/`Selector` through the frozen
  NEXUS-120 primitives;
- node budget and holdout protocol;
- initial library: empty;
- five acquisition orders: `simple_to_complex`, `complex_to_simple`,
  `random_1`, `random_2`, `random_3` (seeds `121001..121003`).

Changed variable: acquisition order only.

## Abstraction learning

After each solved task:

1. If the solved expression used library abstractions, expand it recursively
   back to the base `S`/`add`/`var`/`num` AST.
2. Traverse all subexpressions of every raw solution so far. Ignore size-1
   leaves and subexpressions that do not contain `a`.
3. Any base subexpression appearing in at least two distinct solved tasks and
   not already in the library becomes `abs_NN` with parameter `a`. Entries are
   ordered deterministically by base size and expression representation.
4. Add its native VM definition to the arm's isolated memory; later search may
   apply `abs_NN` only to `a` and compose its output with `S`/`add`.
5. Record a post-hoc compressed form of the raw solution for inspection.

Named abstractions are persisted to `arms/<arm>/library.json` with support task
IDs, AST, dependencies, and definition hash.

## Persistence and integrity checks

For each arm:

- the library is saved and reloaded into fresh native VM memory;
- persisted definition hashes must match the original ASTs;
- every reloaded abstraction is executed on sample inputs `0,1,2,3`; outputs
  must be non-null and identical to pre-save outputs;
- for every solved task, the solved AST (under reloaded memory), raw expanded
  AST (under base memory), and compressed AST (under reloaded memory) must all
  reproduce the full visible and holdout sets;
- reloaded entry names/count must match the saved library.

## Metrics

- tasks solved / failed, in acquisition order;
- holdout correctness (scoring only, never used for synthesis);
- search nodes and seconds per task/total;
- number of tasks that used a library abstraction;
- abstractions learned, their support tasks, and final library size;
- persistence/integrity result.

## Limits

- Exact shared-subexpression extraction, not full anti-unification; it does not
  invent a fresh parameterized pattern for structurally different terms.
- A shared subexpression may also happen to be a solved task root; the selection
  rule is support across >=2 tasks, not root storage.
- Absent library pruning/compression; extra library calls enlarge the search
  grammar, so node counts need not be lower than NEXUS-121 even when abstraction
  reuse is real.
- `complex_to_simple` may fail before prerequisites are learned; that is a
  meaningful order effect, not a bug.
- No neural weights, no external LLM, no sealed exams; promotion `NONE`.
