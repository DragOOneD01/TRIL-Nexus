# NEXUS-099 owner run guide

NEXUS-099 tests the transformer direction discussed after the 097R1/098
results: a larger offline paraphrase corpus plus a compact 4-layer/dim-192
seq2seq transformer with pointer copy, trained locally from scratch.

## Corpus

`corpus099.py` extends the 097R1 corpus with:

- more assertion/correction/fact paraphrase templates over train-only keys/values;
- more social/identity/skills/limits/turn paraphrases;
- more contrastive forms;
- 600 composed social+request utterances;
- 300 controlled multi-claim sequences for reverse training.

Development, reverse-development and the sealed examination are unchanged from
NEXUS-094R1; overlap checks fail closed.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-099\run.py --mode all --device cuda --updates 4096 --seed 990031 --out .\NEXUS-099\runs\transformer-v1
```

If the folder exists, use a fresh name such as `transformer-v2`.

## Inspect

- `NEXUS-099\runs\transformer-v1\prepared\seal.json`
- `NEXUS-099\runs\transformer-v1\diagnostics.jsonl`
- `NEXUS-099\runs\transformer-v1\training.json`
- `NEXUS-099\runs\transformer-v1\summary.json`
- `NEXUS-099\runs\transformer-v1\cold-exam\summary.json`

Compare raw dev/exam forward, reverse and grounded metrics with arm-C and
097R1. Promotion remains `NONE`.
