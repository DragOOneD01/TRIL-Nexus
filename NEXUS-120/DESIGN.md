# NEXUS-120 design — bounded synthesis + library learning

## Motivation

NEXUS-007 REPLAY protected old neural competencies during continual learning;
NEXUS-119 showed that replay training on a small language lesson did not help
the remaining language hop. NEXUS-120 separates the next question from frozen
neural weights: can procedure synthesis plus a learned procedure library
improve acquisition of subsequent procedures on the native formal VM?

No neural model is frozen or trained here. All learning is persisted procedure
knowledge in isolated `nexus015g` VM memory.

## Native execution

- `nexus015g.VM` executes candidate ASTs and the `add` prelude.
- `nexus015g.Selector` performs branch selection/verification.
- `add` is a supplied native prelude definition, not a synthesized target.
- Candidate expressions are checked on visible examples only; holdout inputs
  are evaluated after candidate selection.

## Search grammar

Expression size is AST-node count:

- leaves (size 1): variable `a`, constants `0`, `1`, `2`, and (in the library
  arm) calls to learned unary library procedures on `a`;
- `S(expr)` is unary;
- `add(expr, expr)` is binary;
- maximum expression size is 5.

This is deliberately bounded and typed; it is not general program synthesis.

## Library learning arms

- `no_library`: each task starts from the base grammar; previous solutions are
  not reused.
- `library`: after each verified task solution, the procedure is added to an
  isolated library and memory as `learned_<task_id>`. Later search includes
  those procedures as unary library calls applied to `a`; outputs can be
  composed with `S`/`add`.
- Library entries record task origin, AST, dependencies and definition hash;
  `library.json` is saved and reloaded into a fresh VM memory to verify that
  learned procedures persist and reproduce visible/holdout results.

## Task sequence

Tasks are ordered to test whether reuse helps acquisition:

1. `shift2` (x+2);
2. `shift3` (x+3);
3. `double` (2x);
4. `triple` (3x);
5. `double_plus_one` (2x+1);
6. `triple_plus_one` (3x+1);
7. `four_x` (4x);
8. `double_plus_three` (2x+3).

Without a library, tasks 6–8 require expressions larger than the size-5
search limit; with the learned library they are small compositions of earlier
procedures. This tests the specific hypothesis that learned abstractions
improve subsequent acquisition, not just direct lookup of stored answers.

## Limits

- The result is bounded and synthetic; no claim of DreamCoder-scale library
  compression or open-ended synthesis.
- Library entries are whole verified task procedures (not full anti-unification
  of arbitrary repeated subterms); this is documented as a limitation.
- No neural weights, no external LLM, no production promotion.
