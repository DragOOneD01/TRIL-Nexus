# NEXUS-095 owner run guide

Matched comparison of three learned translator options, all with the same
frozen cognitive core and the same prepared study/development/sealed exam
splits as NEXUS-094R1:

- **A — repaired 081/R9 pointer**: separate forward and reverse 081/R9
  transducers, warm-started from the protected NEXUS-093 parent, trained with
  balanced batched pointer supervision and replay.
- **B — compact seq2seq from scratch**: larger 2-layer/dim-128 transducer with
  word + character-ngram features and copy, trained from scratch.
- **C — learned modular parser + seq2seq reverse**: learned template classifier
  and learned slot pointer for forward, with a seq2seq transducer trained from
  scratch for reverse realization.

No hardcoding, no phrase-to-answer lookup, no external LLM, and no translator
veto over TRIL's decision path. Options D and E are excluded.

## Run all three arms

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-095\run.py --mode all --arm all --device cuda --updates 2048 --seed 950031 --out .\NEXUS-095\runs\arm-comparison-v1
```

If `arm-comparison-v1` already exists, use a fresh name such as
`arm-comparison-v2`. The command prepares the shared splits once, then trains
and cold-examines A, B and C in separate child processes under
`arm-A`, `arm-B`, `arm-C`. Each arm writes its own `training.json`,
`summary.json`, `cold-exam/`, `diagnostics.jsonl`, `REPORT.md` and
`results.zip`; the parent writes a combined `summary.json` and `REPORT.md`.

## Optional single arm

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-095\run.py --mode all --arm A --device cuda --updates 2048 --seed 950031 --out .\NEXUS-095\runs\arm-A-v1
```

Use `--arm B` or `--arm C` for the other arms.

## Inspect

- `NEXUS-095\runs\arm-comparison-v1\REPORT.md`
- `NEXUS-095\runs\arm-comparison-v1\arm-A\summary.json`
- `NEXUS-095\runs\arm-comparison-v1\arm-B\summary.json`
- `NEXUS-095\runs\arm-comparison-v1\arm-C\summary.json`
- each arm's `training.json`, `diagnostics.jsonl`, `cold-exam\summary.json`
- `cold-exam\independent-exam-native.json` and `independent-exam-integrated.json`

## Files

- `AGENTS.md`: release rules.
- `models095.py`: arms A, B and C model definitions, batched supervision and
  parser loss.
- `train095.py`: matched training, development selection and calibration.
- `exam095.py`: cold-exam adapter reusing NEXUS-094 examination logic with
  NEXUS-095 restore.
- `run.py`: owner entry point with pinned 093/094/094R1/094R2 sources.

Promotion remains `NONE`; all failures, regressions and unavailable gates are
reported honestly.
