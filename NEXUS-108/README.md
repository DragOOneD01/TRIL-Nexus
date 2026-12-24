# NEXUS-108 owner run guide

NEXUS-108 tests whether factorized semantics composes on **held-out factor combinations**:

- 4 factors: intent / relation / structure / polarity;
- study contains all positive statements and negative possession, but **no negative containment**;
- development/exam include novel negative-containment combinations and unseen entity/item/quantity vocabularies;
- the factorized model has separate heads and serialized factor labels for reverse;
- the flat baseline has one joint combination head (same 128x2 model and copy bindings) and cannot represent unseen combinations.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-108\run.py --mode all --device cuda --updates 1024 --seed 108031 --out .\NEXUS-108\runs\compositional-v1
```

If the folder exists, use a fresh name such as `compositional-v2`.
Status: **IMPLEMENTED_NOT_RUN**.
