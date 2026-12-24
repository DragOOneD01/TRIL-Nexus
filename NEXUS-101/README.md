# NEXUS-101 owner run guide

NEXUS-101 tests the hypothesis that reverse realization was weak because it
learned English from scratch together with frame -> English mapping. It freezes
the best forward parser (NEXUS-100R1) and trains only a separate reverse model:

1. initialize from the protected NEXUS-093 step-2048 transducer, copying all
   shared vocabulary rows and non-vocabulary weights onto the expanded vocabulary;
2. English pretraining on study/replay English texts only, using the existing
   pointer decoder with an empty source (`@rev` marker) and an English target;
3. frame-sequence -> English training on study pairs + legacy replay reverse,
   with a small English-LM retention loss;
4. selection on reverse-development (exact probes + reverse NLL).

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-101\run.py --mode all --device cuda --updates 4096 --pretrain-updates 1024 --seed 101031 --base-fit .\NEXUS-100R1\runs\factorial-topk-v1 --out .\NEXUS-101\runs\reverse-prior-v1
```

If the folder exists, use a fresh name such as `reverse-prior-v2`.

## Inspect

- `NEXUS-101\runs\reverse-prior-v1\pretrain.json`
- `NEXUS-101\runs\reverse-prior-v1\baseline.json`
- `NEXUS-101\runs\reverse-prior-v1\diagnostics.jsonl`
- `NEXUS-101\runs\reverse-prior-v1\training.json`
- `NEXUS-101\runs\reverse-prior-v1\summary.json`
- `NEXUS-101\runs\reverse-prior-v1\cold-exam\summary.json`

Compare reverse-dev probes, `reverse_nll_mean`, grounded rate and realization
with NEXUS-100R1 (same frozen forward parser) and NEXUS-099/098. Promotion
remains `NONE`.
