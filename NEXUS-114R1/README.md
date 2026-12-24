# NEXUS-114R1 owner run guide

Fixes the two NEXUS-114 audit issues:

1. `how many figs does vera have?` was wrongly marked `unparsed` because the
   roundtrip selected `own` instead of `have` (frame mismatch 2 with a strict
   threshold 1). Translator support now tolerates up to 2 substitutions while
   realizer fidelity stays strict at 1.
2. The evidence-insufficient probe used an empty world, causing the native
   planner to return a generic inventory-limit error instead of
   `missing_world_knowledge`. The probe now supplies an unrelated fact
   (`vera` has 3 `apples`) so the missing `figs` fact is reported correctly.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-114R1\run.py --device cuda --beam 16 --split-fit-dir .\NEXUS-113R1\runs\split-v1 --adversarial-fit-dir .\NEXUS-113R1\runs\verifier-v1 --out .\NEXUS-114R1\runs\epistemic-v1
```

If the output folder exists, use a fresh name such as `epistemic-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
