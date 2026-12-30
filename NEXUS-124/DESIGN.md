# NEXUS-124 design — Evidence-Grounded Intermediate Competency Discovery

## Research question

Can the system detect that a target task exceeds its current procedural library,
formulate a bounded intermediate competency from available evidence, verify and
acquire it, return to the target, and demonstrate that the new competency
causally enables the target and transfers to an independent target?

This is deliberately isolated from HRL dialogue/access integration. The
mechanism is an experimental symbolic procedure-discovery layer; it does not
replace HRL or implement autonomous curriculum control.

## What counts as evidence

Runtime discovery receives only:

- target visible input/output examples (`0..4`);
- current whole-root procedure library and native VM definitions;
- base primitives `S`, `add`, constants and grammar bounds.

It never receives holdout values, target solution ASTs, prerequisite maps or
task-metadata hints for discovery. Holdout `5..8` is scored only after a
candidate is selected.

## Mechanism

### Seed phase

Acquire `shift2`, `double`, `triple` in order with the frozen NEXUS-120
whole-root library mechanism. Save and reload the seed library.

### Candidate hypothesis pool

Build a bounded pool of unary expressions over the seed library/base grammar up
to `AUX_MAX_SIZE = 3`. Evaluate each candidate on public probe inputs `0..4`
with the native VM via a temporary candidate definition. Reject:

- expressions without `a`;
- non-executable results;
- constant or identity behaviors;
- behaviors already represented by a library entry.

Each distinct behavior on the public probes is represented once by its first
deterministic AST (ordered by size then enumeration order).

### Target gap test

For each case:

1. run target visible synthesis with the seed library (baseline);
2. if baseline fails, for each candidate `h` add it temporarily as a leaf
   procedure and test whether target synthesis matches all visible examples
   within the existing size-5 grammar and node budget;
3. classify by distinct enabling behavioral classes:
   - `0` -> `ABSTAIN_NO_HYPOTHESIS`;
   - `>1` -> `AMBIGUOUS_HYPOTHESES` (no commitment; uncertainty preserved);
   - `1` -> commit as `learned_<case>_aux(a)`.

### Utility, transfer and persistence

When one `h` is committed:

- retry target with `h`; require all visible examples and final AST calls `h`;
- run ablation without `h`: target must fail for utility;
- optional independent transfer target: baseline without `h` must fail, with
  `h` must succeed and call `h`;
- save/reload the case library and verify entries plus solved/transfer ASTs on
  visible and holdout examples.

Reported dimensions: execution validity (VM execution on public probes),
empirical validity (target matches visible with `h`), cognitive utility
(ablation-qualified contribution), transfer (independent target), abstention
and total node/time cost.

## Cases

- `identifiable_fourteen_x` — intended positive gap; transfer to
  `twelve_x_transfer`;
- `ambiguous_ten_x` — several distinct intermediate procedures enable target;
- `unsolvable_square` — target inconsistent with the affine grammar family;
- `unreachable_twenty_x` — no intermediate in the bounded pool reaches target.

## Limits

- intermediate procedures are bounded reusable macros composed from existing
  library/base primitives, not new primitives or semantic analogy;
- ambiguity is measured relative to the defined probe inputs and candidate
  pool; unseen input differences are not magical knowledge;
- auxiliary search has its own cost, reported separately and in total; per
  target attempt stays at the frozen size/node budget;
- synthetic affine domain only; no neural weights, no external LLM, no HRL
  integration, promotion `NONE`.
