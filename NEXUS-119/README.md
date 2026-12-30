# NEXUS-119 owner run guide

Continual language acquisition experiment testing whether training with
REPLAY can improve the remaining relation/linguistic hop while preserving old
language competence.

## Design

- Frozen baseline: NEXUS-115 parse checkpoint
  `NEXUS-115/runs/predicate-v1/parse-step-0512.pt`.
- `Factor119` = Factor115 with the NEXUS-118 hybrid structural mask built into
  `parse_parts`.
- New lesson (`corpus119.py`): new entity/item/type/color/quantity pools and
  third-person/base forms `keeps`, `stores`, `houses`, etc.; disjoint from the
  frozen NEXUS-118 probes; old NEXUS-115 `study.json` is used only as replay.
- Arms:
  - `new_only`: new lesson only;
  - `replay`: new lesson + old NEXUS-115 study replay, weight 0.5.
- Matching: same baseline, seed, batch size 16, replay batch 8 (replay arm),
  LR, update budget, hybrid mask and checkpoint steps.
- Selection: old development retention (loss of previously correct items <=
  1%, at least 1 allowed only for rounding) and new development exact accuracy.
- Final frozen probes: the 51 NEXUS-118 diagnostic probes, held out from
  selection. No sealed exam, no external LLM.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-119\run.py --device cuda --updates 256 --seed 119031 --out .\NEXUS-119\runs\continual-v1
```

If the output folder exists, use a fresh name such as `continual-v2`.
Outputs include `summary.json`, `results.json`, `REPORT.md`,
`diagnostics.jsonl`, `prepared/`, per-arm training/checkpoints and
`results.zip`. Promotion remains `NONE`.
