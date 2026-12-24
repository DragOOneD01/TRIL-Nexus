# NEXUS-113 owner run guide

NEXUS-113 implements Semantic Contract v2 after the NEXUS-112 audit found that
`which locker ...` and `which bag ...` collapsed to the same schema because
the queried container type was lost.

What changes:

- generic queried-entity constraints represented as a set of `(attribute, value)` pairs (`@type`, `@color`), values copied from surface tokens;
- `@which_entity` generalizes the old `@which_container` structure over containment and possession WH-questions;
- new corpus with 18 study templates / 288 rows / 128 matched polarity pairs; dev/exam have 20 templates / 160 rows with unseen entities, types, colors and the held-out combination;
- factorized parser + constraint presence/value heads; staged parse->reverse; frozen Stage-A parser verifier and beam verification.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-113\run.py --mode all --device cuda --updates 512 --beam 16 --seed 113031 --out .\NEXUS-113\runs\contract-v2-v1
```

If the output folder exists, use a fresh name such as `contract-v2-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
