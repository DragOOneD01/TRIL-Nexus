# NEXUS-121R1 owner run guide

Acquisition-order experiment with a shared-subexpression abstraction library
over the native 015G formal VM. No neural weights are frozen or trained;
learning is only isolated native VM procedure memory plus persisted
abstraction-library JSON.

## What changed from NEXUS-121

NEXUS-121 stored each solved task root as a library entry. NEXUS-121R1 instead
builds its library only from shared subexpressions:

1. each solved expression is expanded to its raw base AST (`S`, `add`, `a`,
   small constants);
2. every subexpression containing `a` with AST size >= 2 is collected;
3. a subexpression becomes `abs_NN(a)` only if it appears in at least two
   distinct solved tasks;
4. later tasks may reuse `abs_NN(a)` as a unary procedure and compose it with
   `S`/`add`.

Some shared subexpressions can coincide with a solved task root; selection is
by shared-subexpression evidence, not by storing every task root. This is exact
structural sharing, not full anti-unification or DreamCoder-scale library
learning.

## Arms

Same eight tasks and five fixed orders as NEXUS-121, with per-arm reset:

- `simple_to_complex`: `shift2 → shift3 → double → triple → double_plus_one →
  triple_plus_one → four_x → double_plus_three`;
- `complex_to_simple`: reverse order;
- `random_1`, `random_2`, `random_3`: pre-registered shuffles with fixed seeds
  `121001`, `121002`, `121003`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-121R1\run.py --out .\NEXUS-121R1\runs\abstraction-v1
```

If the output folder exists, use a fresh name such as `abstraction-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `arms/<arm>/library.json` and
`results.zip`. Promotion remains `NONE`.
