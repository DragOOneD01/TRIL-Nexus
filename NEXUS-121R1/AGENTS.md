# NEXUS-121R1

Acquisition-order experiment with a real shared-subexpression abstraction
library, building on the frozen NEXUS-120 tasks/native synthesis primitives and
the frozen NEXUS-121 order protocol. Root TRIL-Nexus instructions apply; all
earlier versions and artifacts remain read-only.

- Reuses `NEXUS-120/tasks120.py` and `NEXUS-120/synth120.py` read-only; no
  neural weights, no frozen neural model, no neural training, no external LLM.
- Same five fixed acquisition orders and eight tasks as NEXUS-121, with the
  same typed grammar, size limit 5, node budget, native `add` prelude and empty
  initial library per arm.
- Abstractions are NOT whole solved task roots. After each solved task, solved
  expressions are expanded back to base `S`/`add`/`var`/`num` ASTs; every
  subexpression containing `a` with AST size >= 2 is collected. A subexpression
  becomes a reusable unary abstraction `abs_NN(a)` only when it appears in at
  least two distinct solved tasks.
- Later synthesis can call abstractions on `a` and compose their outputs with
  `S`/`add`; native `nexus015g.VM`/`Selector` executes and verifies candidates.
- Visible examples are solver input; holdout values are scoring-only.
- Each arm saves and reloads its own `arms/<arm>/library.json`; reload verifies
  definition hashes, abstraction sample outputs before/after reload, and
  solved/raw/compressed expression results.
- New outputs go under fresh `NEXUS-121R1/runs` folders. Promotion remains
  `NONE`.
