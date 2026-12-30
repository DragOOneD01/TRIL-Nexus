# NEXUS-121R2

Fix revision of NEXUS-121R1 for the shared-subexpression abstraction-library
acquisition-order experiment. Root TRIL-Nexus instructions apply; NEXUS-120,
NEXUS-121 and the failed NEXUS-121R1 run remain read-only.

- NEXUS-121R1 failed its reload integrity check because it hashed `repr(ast)`,
  which changed when JSON reload normalized inner argument lists to tuples.
  NEXUS-121R2 hashes a canonical JSON form of the AST that is invariant across
  tuple/list representation; learning behavior and experiment design are
  otherwise unchanged.
- Reuses frozen `NEXUS-120/tasks120.py`, `NEXUS-120/synth120.py` and the
  NEXUS-121R1 abstraction helper functions read-only; no neural weights, no
  frozen neural model, no neural training, no external LLM.
- Same five acquisition orders, eight tasks, typed grammar, size limit 5, node
  budget, native `add` prelude and empty initial library per arm.
- Abstractions are shared base subexpressions containing `a` with AST size >= 2
  appearing in at least two distinct solved tasks; they are reusable unary
  procedures `abs_NN(a)`, not whole-root task lookup entries.
- Visible examples are solver input; holdout values are scoring-only.
- Each arm saves/reloads `arms/<arm>/library.json`; reload verifies canonical
  definition hashes, abstraction sample outputs before/after reload, and
  solved/raw/compressed expression results.
- New outputs go under fresh `NEXUS-121R2/runs` folders. Promotion remains
  `NONE`.
