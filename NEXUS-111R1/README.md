# NEXUS-111R1 owner run guide

Fixes the beam tuple-ordering bug from NEXUS-111. Stage-B training had reached
160/160 dev parse and 4/10 novel greedy realization before failing in the
post-training dev beam diagnostic.

Two options:

## Recover existing NEXUS-111 checkpoints (recommended, no retraining)

Uses `NEXUS-111\runs\staged-beam-v1` read-only; its sealed exam was never
opened because the failure occurred before the cold exam. Output goes to a
fresh NEXUS-111R1 run folder.

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-111R1\run.py --mode recover --source-fit-dir .\NEXUS-111\runs\staged-beam-v1 --device cuda --beam 16 --out .\NEXUS-111R1\runs\recovered-beam-v1
```

## Fresh staged training

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-111R1\run.py --mode all --device cuda --updates 512 --beam 16 --seed 111031 --out .\NEXUS-111R1\runs\staged-beam-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
