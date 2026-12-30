# NEXUS-122 owner run guide

Continuation of the NEXUS-121 whole-root procedure library experiment, extended
to 16 affine tasks and seven acquisition orders.

## What it tests

NEXUS-121 showed that acquisition order matters for the 8-task NEXUS-120 set
with a whole-root procedure library. NEXUS-122 checks whether the effect
persists when the same mechanism is scaled to 16 tasks and five pre-registered
random permutations.

## Design

- base memory: native `add` prelude and built-in `S`;
- grammar: typed expressions over `a`, constants `0..2`, `S`, `add`, and learned
  whole-root unary procedures applied to `a`, max expression size 5;
- 16 tasks: `shift2`, `shift3`, `shift4`, `double`, `triple`,
  `double_plus_one`, `triple_plus_one`, `four_x`, `double_plus_three`,
  `double_plus_five`, `five_x`, `quadruple_plus_one`, `quadruple_plus_two`,
  `six_x`, `eight_x`, `five_x_plus_one`;
- visible examples `0..4` are solver input; holdout examples `5..8` are scoring
  only;
- after a verified solve, the complete expression is stored as
  `learned_<task_id>(a)` in that arm's isolated library; later search may reuse
  and compose it;
- seven arms: `simple_to_complex`, `complex_to_simple`, `random_1`..`random_5`
  with fixed seeds `122001..122005`;
- persistence: saved/reloaded `library.json` must match names, abstract entry
  sample outputs and solved-task visible/holdout results.

This is not the NEXUS-121R1/R2 shared-subexpression abstraction branch; it is
the whole-root library line.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-122\run.py --out .\NEXUS-122\runs\whole-root-v1
```

If the output folder exists, use a fresh name such as `whole-root-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `arms/<arm>/library.json` and
`results.zip`. Promotion remains `NONE`.
