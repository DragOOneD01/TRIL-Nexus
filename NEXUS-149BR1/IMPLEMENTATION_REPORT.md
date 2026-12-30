# NEXUS-149BR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.**

## Failure diagnosed in 149B

- `extended_math_selfcheck` all false: `evaluate()` rejected scalar literals
  passed as `a`/`b`/`value`; every nested scalar raised `malformed program`.
- `curriculum_hashes_unique` false: identical template outputs could repeat
  across splits; deterministic de-dup added.

## Fix

Local fixed copies of `math_runtime149b.py` and `curriculum149b.py` shadow 149B
modules via shim; `run.py` sets version `NEXUS-149BR1` and fresh output path.
No training/network/benchmark access; no logic beyond these fixes changed.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149BR1\run.py --device cuda --out .\NEXUS-149BR1\runs\foundation-v1
```
