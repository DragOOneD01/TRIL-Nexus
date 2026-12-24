# NEXUS-107R1 owner run guide

Fixes the relation-key bug in NEXUS-107 corpus generation. Same factorized
semantic translator (128x2) with intent/relation/structure heads and explicit
copy/binding of owner, item and quantity.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-107R1\run.py --mode all --device cuda --updates 2048 --seed 107031 --out .\NEXUS-107R1\runs\factorized-v1
```

If the folder exists, use a fresh name such as `factorized-v2`.
Status: **IMPLEMENTED_NOT_RUN**.
