# NEXUS-115 owner run guide

NEXUS-115 targets the predicate-wall found in NEXUS-112/113:

- parse masks only known role/constraint argument values;
- OOV non-argument tokens keep shape and character n-grams, so unseen predicate morphology can be used;
- study has base stems `keep/store/house` only in base forms (`does not keep`, `does not store`, ...);
- dev/exam use unseen third-person forms `keeps/stores/houses` (stems seen only in base form);
- completely unseen stems `retain/enclose` are evaluated separately as a diagnostic ceiling.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-115\run.py --mode all --device cuda --updates 512 --beam 16 --seed 115031 --out .\NEXUS-115\runs\predicate-v1
```

If the output folder exists, use a fresh name such as `predicate-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
