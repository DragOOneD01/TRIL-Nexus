# NEXUS-116 owner run guide

NEXUS-116 tests conservative **mutual parser/reverse learning** on top of the
NEXUS-115 open-predicate checkpoint:

- active reverse generates study-frame paraphrases (beam);
- frozen NEXUS-115 anchor parser accepts only candidates that are semantic
  exact, surface-faithful (`frame mismatch <= 2`) and near-top (`score gap <= 1.0`);
- accepted pairs train both:
  - reverse -> parser (parser learns from parser-approved generated English);
  - parser -> reverse (reverse distills parser-approved faithful realizations);
- no dev/exam target is used; fresh dev/exam excludes prior NEXUS-115 evaluation surfaces.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116\run.py --mode all --device cuda --source-fit-dir .\NEXUS-115\runs\predicate-v1 --updates 256 --beam 16 --seed 116031 --out .\NEXUS-116\runs\mutual-v1
```

If the output folder exists, use a fresh name such as `mutual-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
