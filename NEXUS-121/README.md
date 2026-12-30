# NEXUS-121 owner run guide

Acquisition-order experiment on the NEXUS-120 synthesis + library learning
setup. No neural weights are frozen or trained; learning is only the isolated
native VM procedure library.

## Arms

All arms use the same 8 tasks, typed grammar, max expression size 5, node
budget, native `add` prelude and empty initial library:

- `simple_to_complex`: `shift2 → shift3 → double → triple → double_plus_one →
  triple_plus_one → four_x → double_plus_three`;
- `complex_to_simple`: reverse of that order;
- `random_1`, `random_2`, `random_3`: pre-registered shuffles with fixed seeds
  `121001`, `121002`, `121003`.

Each arm resets its library, accumulates only its own verified procedures, and
saves/verifies `arms/<arm>/library.json`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-121\run.py --out .\NEXUS-121\runs\order-v1
```

If the output folder exists, use a fresh name such as `order-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, per-arm libraries and `results.zip`.
Promotion remains `NONE`.
