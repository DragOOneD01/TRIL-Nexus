# NEXUS-131 owner run guide

**Language Component Diagnostic: parser vs reverse/realizer.**

## What it tests

Fresh in-contract probes separate three layers on frozen checkpoints:

1. **Parser semantics:** gold text → frame, original vs hybrid structural mask.
2. **Reverse/realizer:** gold frame → greedy/beam text; surface fidelity via
   `frame_mismatch <= 1`, independent of same-parser roundtrip.
3. **Composed roundtrip:** generated text → hybrid/original parser exact;
   error attribution:
   - `parser_semantic_error`;
   - `reverse_realizer_error`;
   - `roundtrip_parser_error`;
   - `match`.

## Checkpoints

- `NEXUS-115` parse step 512;
- `NEXUS-116R1` composed step 256.

Frozen, sidecar-verified, no training, no modification.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-131\run.py --device cuda --beam 8 --out .\NEXUS-131\runs\component-v1
```

If the output folder exists, use a fresh name such as `component-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `cases.json` and `results.zip`.
Promotion remains `NONE`.
