# NEXUS-103 owner run guide

NEXUS-103 is a bounded architecture step: it **does not grow the transformer**.
It freezes the NEXUS-100R1 model and adds a compositional planner + critic for
response realization:

- **plans**: full frame sequence, contiguous two-part splits, and per-frame units;
- **realizer**: the frozen learned realizer verbalizes each unit;
- **critic**: the frozen parser must round-trip the composed text to the exact
  requested frame sequence; among verified plans the lowest reverse NLL wins;
  if none verify, the original full realization is returned unchanged.

This targets multi-frame/composed realization, where 100R1 commits correct
frames but fails to express them coherently.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-103\run.py --mode all --device cuda --seed 103031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-103\runs\planner-v1
```

No training loop is needed; the checkpoint is a pinned reference to the frozen
100R1 base plus planner mode. If the folder exists use a fresh name.

## Inspect

- `NEXUS-103\runs\planner-v1\baseline.json` (base vs planner dev/reverse metrics)
- `NEXUS-103\runs\planner-v1\training.json`
- `NEXUS-103\runs\planner-v1\summary.json`
- `NEXUS-103\runs\planner-v1\cold-exam\summary.json`

Compare `reverse`, `multi_frame`, `composed`, `realized`, `meaning` and
`grounded` with NEXUS-100R1. Promotion remains `NONE`.
