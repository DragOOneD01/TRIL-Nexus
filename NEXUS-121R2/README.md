# NEXUS-121R2 owner run guide

Fix revision of NEXUS-121R1: same acquisition-order + real abstraction-library
experiment, with canonical AST hashes so persisted `library.json` reloads pass
integrity verification.

## Why R2 exists

NEXUS-121R1 solved the `simple_to_complex` arm (8/8 tasks, 4/4 holdout each)
but failed at persistence reload with:

```text
ValueError: Definition hash mismatch for persisted abstraction: abs_01
```

Cause: R1 hashed `repr(ast)` where call arguments are stored as lists; JSON
reload converted nested lists to tuples, changing `repr` even though the AST
semantics were identical. R2 hashes canonical JSON AST values instead. The
failed R1 run remains untouched at `NEXUS-121R1/runs/abstraction-v1`.

## What it does

- same 8 tasks and five fixed orders as NEXUS-121/121R1, per-arm reset;
- each solved expression is expanded to base `S`/`add`/`a`/constants AST;
- subexpressions containing `a` with AST size >= 2 appearing in at least two
  distinct solved tasks become `abs_NN(a)`;
- later synthesis may call `abs_NN(a)` and compose with `S`/`add`;
- persistence checks canonical definition hashes, abstraction outputs on
  `0,1,2,3` before/after reload, and solved/raw/compressed results on visible
  and holdout examples.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-121R2\run.py --out .\NEXUS-121R2\runs\abstraction-v1
```

If the output folder exists, use a fresh name such as `abstraction-v2`.

Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `arms/<arm>/library.json` and
`results.zip`. Promotion remains `NONE`.
