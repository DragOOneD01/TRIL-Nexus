# NEXUS-121R2 design — order effect with shared-subexpression abstractions

## Relation to NEXUS-121R1

NEXUS-121R1 demonstrated that the abstraction-library synthesis can solve the
`simple_to_complex` arm, but its new reload hash check failed before saving the
arm summary because `repr(ast)` was not stable across JSON tuple/list
normalization. NEXUS-121R2 changes only persistence hashing:

- canonical plain JSON AST form (tuples/lists both become JSON arrays);
- SHA-256 over canonical JSON with sorted keys;
- reload verifies the canonical hash, then verifies abstraction outputs before
  vs after reload and solved/raw/compressed expression results.

All synthesis, abstraction extraction and verification behavior is otherwise
the same as NEXUS-121R1; earlier artifacts stay read-only.

## Question

Does acquisition order affect synthesis when the library consists of shared
subprogram abstractions extracted across solved tasks rather than whole solved
task roots?

This is a bounded symbolic investigation; it does not claim neural geometric
structures, general program synthesis, or DreamCoder-scale library learning.

## Controlled design

Same for every arm:

- tasks: frozen 8 NEXUS-120 unary tasks, visible examples for synthesis and
  holdout examples for scoring only;
- base memory: native `add` prelude and built-in `S`;
- grammar: typed expressions over `a`, constants `0..2`, `S`, `add`, and
  learned unary abstractions applied to `a`, max size 5;
- native execution/verification: `nexus015g.VM`/`Selector` via frozen
  NEXUS-120 primitives;
- node budget, initial empty library, and holdout protocol;
- five acquisition orders: `simple_to_complex`, `complex_to_simple`,
  `random_1`, `random_2`, `random_3` (seeds `121001..121003`).

Changed variable: acquisition order only.

## Abstraction learning

After each solved task:

1. expand solved expression recursively back to base AST;
2. traverse all subexpressions of all raw solutions so far; ignore size-1
   leaves and subexpressions without `a`;
3. any base subexpression in at least two distinct solved tasks and not already
   in the library becomes `abs_NN` parameterized by `a`;
4. add its native VM definition to the arm's isolated memory;
5. record a post-hoc compressed form of the raw solution for inspection.

## Persistence and integrity

- saved entries carry canonical `definition_sha256`;
- reload checks version, unique `abs_*` names, canonical hash, and rebuilds
  fresh native VM memory;
- every reloaded abstraction runs on `0,1,2,3`; outputs must be non-null and
  identical to pre-save outputs;
- for every solved task, solved AST (reloaded memory), raw expanded AST (base
  memory), and compressed AST (reloaded memory) must reproduce all visible and
  holdout examples;
- reloaded entry count/names must match the saved library.

## Metrics and limits

- solved/failed tasks, holdout, nodes, seconds, reused tasks, library entries,
  support tasks, persistence result;
- exact shared-subexpression extraction, not full anti-unification; some shared
  subexpressions may coincide with a solved task root;
- no library pruning; extra library calls enlarge the search grammar;
- no neural weights, no external LLM, no sealed exams; promotion `NONE`.
