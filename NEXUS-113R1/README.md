# NEXUS-113R1 owner run guide

NEXUS-113 showed two independent issues:

1. Frozen Stage-A verifier was weaker than the active model (teacher parse 136/160, color present 0/16; active constraints 160/160). Stage-A selection did not track per-attribute balance.
2. Generalizing `@which_entity` across possession and containment while holding out containment-negative made the `which ... does not ...` frame occur only for possession in study; all 16 novel rows failed only on relation.

NEXUS-113R1 supports two separate arms (fresh dev/exam vocabularies in both):

## Arm 1 — verifier/selection fix (original split, active verifier)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-113R1\run.py --mode all --device cuda --split original --verifier active --updates 512 --beam 16 --seed 113131 --out .\NEXUS-113R1\runs\verifier-v1
```

## Arm 2 — shifted split (all @which_entity factor combos in study, active verifier)

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-113R1\run.py --mode all --device cuda --split shifted --verifier active --updates 512 --beam 16 --seed 113131 --out .\NEXUS-113R1\runs\split-v1
```

Optional verifier ablation (same shifted split with frozen Stage-A verifier):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-113R1\run.py --mode all --device cuda --split shifted --verifier teacher --updates 512 --beam 16 --seed 113131 --out .\NEXUS-113R1\runs\split-teacher-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
