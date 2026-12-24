# NEXUS-109 owner run guide

NEXUS-109 addresses the NEXUS-108 failure (0/40 novel combinations):

- study covers 15/16 factor combinations; only one `(relation, intent, structure, polarity)` combination is held out;
- factorized model adds **additive factor embeddings** (`intent/relation/structure/polarity`) as encoder context for reverse generation, in addition to serialized labels;
- flat baseline uses one joint combination head;
- dev/exam test held-out combination plus unseen owner/item/quantity vocabularies.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-109\run.py --mode all --device cuda --updates 1024 --seed 109031 --out .\NEXUS-109\runs\compositional-v1
```

If the folder exists, use a fresh name such as `compositional-v2`.
Status: **IMPLEMENTED_NOT_RUN**.
