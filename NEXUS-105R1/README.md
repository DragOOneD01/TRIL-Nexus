# NEXUS-105R1 owner run guide

NEXUS-105R1 is phase B of the grounded language faculty:

1. starts from the NEXUS-105 stage-A selected plan-context realizer;
2. adds a learned **dialogue-history memory** (`history_proj` + `history_norm`)
   on the same 128x2 reverse transducer (no growth);
3. trains with normal reverse examples + legacy replay + study dialogue
   examples built from authored study rows (assertion -> response -> correction
   -> ask);
4. `Contact105` passes each session's actual previous turns to realization and
   keeps history per contact object (no cross-scene leakage);
5. selects on reverse-development exact probes and reverse NLL; cold exam runs
   separately.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-105R1\run.py --mode all --device cuda --updates 4096 --seed 105131 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --prior-fit .\NEXUS-105\runs\plan-memory-v1 --out .\NEXUS-105R1\runs\dialogue-memory-v1
```

If the folder exists, use a fresh name such as `dialogue-memory-v2`.

## Inspect

- `NEXUS-105R1\runs\dialogue-memory-v1\baseline.json`
- `NEXUS-105R1\runs\dialogue-memory-v1\diagnostics.jsonl`
- `NEXUS-105R1\runs\dialogue-memory-v1\training.json`
- `NEXUS-105R1\runs\dialogue-memory-v1\summary.json`
- `NEXUS-105R1\runs\dialogue-memory-v1\cold-exam\summary.json`

Compare `memory`, `correction`, `realized`, `meaning`, `grounded` and the
dialogue/retention gates with NEXUS-105 stage A and NEXUS-100R1. Promotion
remains `NONE`.
