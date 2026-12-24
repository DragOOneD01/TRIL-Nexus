# NEXUS-109R1 owner run guide

Fixes the held-out tuple ordering so the held-out combination is truly excluded
from study and present in exam.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-109R1\run.py --mode all --device cuda --updates 1024 --seed 109031 --out .\NEXUS-109R1\runs\compositional-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
