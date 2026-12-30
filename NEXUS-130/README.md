# NEXUS-130 owner run guide

**Pair-Invariance Causal Repair** — tests whether the NEXUS-116R1
`pair_invariance` bug is a real causal defect.

## Arms

| Arm | Parse batch | Invariance |
|---|---|---|
| A `bug_original` | random study rows like NEXUS-116R1 | original buggy adjacent `paired_indices` |
| B `no_invariance` | same random sampling | weight 0 |
| C `correct_pairs` | paired batch (4 pairs + 8 regular rows) | correct positive/negative partners |
| D `deranged_pairs` | same paired batch as C | mismatched partners (derangement) |
| E `paired_no_invariance` | same paired batch as C/D | weight 0 |

A/B share batch sampling; C/D/E share paired batch sampling, so A vs B and
C vs D/E are clean causal contrasts. B vs C changes both invariance and batch
composition and is not a pure contrast.

## Fresh split

NEXUS-130 prepares a fresh development/exam split excluding prepared surfaces
from NEXUS-115, NEXUS-116 and NEXUS-116R1; the study split stays the frozen
NEXUS-115 study. No historical checkpoint is modified. Cold exam runs in a
separate child process.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-130\run.py --device cuda --updates 256 --seed 116131 --out .\NEXUS-130\runs\pair-repair-v1
```

If the output folder exists, use a fresh name such as `pair-repair-v2`.
`--arms A,B,C,D,E` is the default; `--skip-exam` exists for debugging only.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `manifest.json`, `prepared/`, `arms/<arm>/training.json`,
`arms/<arm>/*.pt`, `arms/<arm>/cold-exam/` and `results.zip`. Promotion
remains `NONE`.
