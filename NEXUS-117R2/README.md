# NEXUS-117R2 owner run guide

Revision of NEXUS-117R1 addressing the two observed weaknesses without changing
the category model or sealed splits:

- **Curriculum schedule fix:** stage 1 includes all positive study rows
  (including positive `@there_in` rows); stage 2 is the `@which_entity`
  positive/negative subtype contrast; stage 3 is full study. For 256 updates
  the allocation is 64 / 64 / 128.
- **Reused faithful realizer:** realization uses the validated NEXUS-116R1
  decomposition (positive-normalized base realizer + learned
  positive-to-negative polarity edit), with parser replay protecting the
  selected NEXUS-117R1 category parser.
- **Same controlled data:** the category-balanced NEXUS-117R1 corpus, held-out
  combination, seed and cold-exam separation are preserved.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-117R2\run.py --mode all --device cuda --arm both --updates 256 --beam 16 --seed 117031 --out .\NEXUS-117R2\runs\hierarchy-v1
```

If the output folder exists, use a fresh name such as `hierarchy-v2`.

Status: **IMPLEMENTED_NOT_RUN**. The coding agent did not execute preparation,
training or examination. The owner starts the run locally. Promotion remains
`NONE`.
