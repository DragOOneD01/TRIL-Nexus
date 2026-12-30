# NEXUS-120 owner run guide

Bounded hypothesis synthesis and procedure library learning over the native
015G formal VM.

## Design

- No neural weights or frozen model: only native VM procedure memory learns.
- Initial VM memory contains the native `add` prelude AST and the built-in
  `S` successor primitive.
- The typed search grammar uses `a`, constants `0..2`, `S(expr)` and
  `add(expr, expr)` up to expression size 5; candidate execution/verification is
  done by `nexus015g.VM` and `Selector`.
- Frozen task oracle: 8 unary integer tasks with visible examples for synthesis
  and hidden holdout examples for scoring only.
- Matched arms:
  - `no_library`: search from the base grammar for every task;
  - `library`: after solving a task, add the verified procedure to an isolated
    procedure library and allow later tasks to reuse library procedures.
- The library arm persists `library.json` and reloads it for a verification
  check.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-120\run.py --out .\NEXUS-120\runs\synthesis-v1
```

If the output folder exists, use a fresh name such as `synthesis-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `library.json`, `manifest.json` and `results.zip`.
Promotion remains `NONE`.
