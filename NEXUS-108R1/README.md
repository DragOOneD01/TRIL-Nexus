# NEXUS-108R1 owner run guide

Fixes the `forward_loss` import. Same harder factorized test (polarity factor,
held-out negative-containment combinations, flat baseline).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-108R1\run.py --mode all --device cuda --updates 1024 --seed 108031 --out .\NEXUS-108R1\runs\compositional-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
