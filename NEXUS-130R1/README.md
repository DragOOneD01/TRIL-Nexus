# NEXUS-130R1 owner run guide

Revision fixing NEXUS-130 fresh-split preparation failure: template 6's finite
development/exam surface pool was exhausted across NEXUS-115, NEXUS-116 and
NEXUS-116R1. This version excludes all prior surfaces, records/skips exhausted
template 6, and proceeds with all other templates.

## Arms

| Arm | Batch | Invariance |
|---|---|---|
| A | random study rows | original buggy adjacent `paired_indices` |
| B | same random batch | weight 0 |
| C | paired batch (4 pairs + 8 regular) | correct partner pairing |
| D | same paired batch as C | deranged partners |
| E | same paired batch as C/D | weight 0 |

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-130R1\run.py --device cuda --updates 256 --seed 116131 --out .\NEXUS-130R1\runs\pair-repair-v1
```

If the output folder exists, use a fresh name such as `pair-repair-v2`.
Cold exam runs in a separate child process. Promotion remains `NONE`.
