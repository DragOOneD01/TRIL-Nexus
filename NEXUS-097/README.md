# NEXUS-097 owner run guide

NEXUS-097 tests the next step after NEXUS-096R1: instead of adding more
calibration layers over the same small study, it builds a **deterministic
offline compositional corpus** and trains the best forward parser architecture
(arm-C modular template + slot-pointer parser, with its reverse seq2seq head)
on it locally.

## Corpus

`corpus097.py` starts from the authored NEXUS-094R1 study and adds:

- systematic slot recombinations over train-only keys/values, including new
  train-only keys/values not present in development or exam;
- all assertion/correction/fact/response surfaces for those recombinations;
- 400 composed social+request utterances from train-only social/request
  paraphrases;
- 300 multi-claim sequences over training claim keys and statuses;
- new train-only identity names.

No dev/exam surface, key or value is used to generate study rows. The prepare
step still fails closed if any surface overlaps development or the sealed exam.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-097\run.py --mode all --device cuda --updates 4096 --seed 970031 --out .\NEXUS-097\runs\corpus-parser-v1
```

If the folder exists, use a fresh name such as `corpus-parser-v2`.

## Inspect

- `NEXUS-097\runs\corpus-parser-v1\prepared\seal.json`
- `NEXUS-097\runs\corpus-parser-v1\diagnostics.jsonl`
- `NEXUS-097\runs\corpus-parser-v1\baseline.json`
- `NEXUS-097\runs\corpus-parser-v1\training.json`
- `NEXUS-097\runs\corpus-parser-v1\summary.json`
- `NEXUS-097\runs\corpus-parser-v1\cold-exam\summary.json`

Compare against NEXUS-095R1 arm-C: the question is whether the larger
compositional corpus raises raw forward generalization and multi-claim
realization on the same sealed exam. Promotion remains `NONE`.
