# NEXUS-122

Continuation of the NEXUS-121 whole-root procedure-library acquisition-order
experiment. Root TRIL-Nexus instructions apply; NEXUS-120, NEXUS-121 and the
NEXUS-121R1/R2 abstraction branches remain read-only.

- Reuses frozen `NEXUS-120/synth120.py` and `nexus015g.py` read-only; no neural
  weights, no frozen neural model, no neural training, no external LLM.
- Uses the NEXUS-121 whole-root library mechanism: every solved task stores its
  complete verified unary procedure as `learned_<task_id>(a)`, reusable by
  later tasks through the bounded typed grammar. This is not the shared-
  subexpression abstraction library from NEXUS-121R1/R2.
- Extends the frozen NEXUS-120/121 task family to 16 affine unary tasks with
  visible examples for synthesis and holdout examples scored only after
  selection.
- Same grammar, max expression size 5, node budget, native `add` prelude and
  empty initial library per arm. Seven fixed acquisition orders:
  `simple_to_complex`, `complex_to_simple`, and five pre-registered random
  permutations with fixed seeds `122001..122005`.
- Each arm resets its isolated library and learns only from its own verified
  solutions; saved `arms/<arm>/library.json` is reloaded and checked for entry
  sample-output persistence and solved-task visible/holdout reproduction.
- New outputs go under fresh `NEXUS-122/runs` folders. Promotion remains
  `NONE`.
