# NEXUS-095R1 owner run guide

NEXUS-095R1 reruns the matched translator-arm comparison **A (repaired 081/R9
pointer)**, **B (compact seq2seq from scratch)** and **C (learned modular parser
+ seq2seq reverse)** with one fix: legacy replay reverse targets containing
tokens outside the vocabulary/source are mapped to the existing `@unk` row
during training instead of aborting the run. Study supervision remains strict;
no runtime hardcoding or phrase lookup was added.

## Run all three arms

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-095R1\run.py --mode all --arm all --device cuda --updates 2048 --seed 950031 --out .\NEXUS-095R1\runs\arm-comparison-v1
```

If the folder exists, use a fresh name such as `arm-comparison-v2`. Each arm
trains and cold-examines in its own child process under `arm-A`, `arm-B`,
`arm-C`; the parent writes combined `summary.json` and `REPORT.md`.

## Inspect

- `NEXUS-095R1\runs\arm-comparison-v1\REPORT.md`
- `NEXUS-095R1\runs\arm-comparison-v1\summary.json`
- `NEXUS-095R1\runs\arm-comparison-v1\arm-A\summary.json`
- `NEXUS-095R1\runs\arm-comparison-v1\arm-B\summary.json`
- `NEXUS-095R1\runs\arm-comparison-v1\arm-C\summary.json`
- each arm's `training.json`, `diagnostics.jsonl`, `cold-exam\summary.json`

No automatic promotion; promotion remains `NONE`.
