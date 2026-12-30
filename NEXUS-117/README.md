# NEXUS-117 owner run guide

Hierarchical type curriculum experiment following the owner insight that
language needs shared category structure with distinct subtypes:

- `locker`, `bag`, `basket`, ... are containers, but different container types;
- `cat`, `dog`, ... are animals, but different animal types;
- `apples`, `pears`, ... are fruits, but different fruit types;
- `books`, `coins`, ... are objects, but different object types.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-117\run.py --mode all --device cuda --arm both --updates 256 --beam 16 --seed 117031 --out .\NEXUS-117\runs\hierarchy-v1
```

If the output folder exists, use a fresh name such as `hierarchy-v2`.

The run prepares the fresh NEXUS-117 study/development/exam splits, trains the
matched `curriculum` and `direct` arms, and runs a separate cold-exam child
process for each arm. Reports and diagnostics are written inside the fresh run
folder (`REPORT.md`, `summary.json`, `manifest.json`, `diagnostics.jsonl`).

Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not execute preparation,
training or examination. Training/examination must be started locally by the
owner. Promotion remains `NONE`.
