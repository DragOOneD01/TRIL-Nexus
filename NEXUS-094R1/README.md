# NEXUS-094R1 owner run guide

NEXUS-094R1 is a training-regime revision of NEXUS-094. Parent weights remain
the NEXUS-093 owner-run step-2048 checkpoint:

- `NEXUS-093/runs/owner-run-v1/step-2048.pt`
- SHA-256 `5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`

All historical 093/094 files are pinned read-only. Outputs must use fresh
folders under `NEXUS-094R1/runs`.

## Full run (preflight + training + cold exam)

Run from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094R1\run.py --mode all --device cuda --updates 2048 --seed 940031 --out .\NEXUS-094R1\runs\owner-run-v1
```

If that folder already exists, use a fresh name such as `owner-run-v2`.

This prepares `prepared/`, runs oracle preflight, trains with balanced batches
of 8 study examples plus 2 replay examples per update, selects by raw
development forward+reverse+replay, calibrates on development only, then runs
the cold examination in a separate process. It writes checkpoints,
`training.json`, `cold-exam/summary.json`, route files, dynamic controls,
retention files, `summary.json`, `REPORT.md` and `results.zip`.

## Inspect

- `NEXUS-094R1\runs\owner-run-v1\diagnostics.jsonl`
- `NEXUS-094R1\runs\owner-run-v1\training.json`
- `NEXUS-094R1\runs\owner-run-v1\baseline.json`
- `NEXUS-094R1\runs\owner-run-v1\summary.json`
- `NEXUS-094R1\runs\owner-run-v1\cold-exam\summary.json`
- `NEXUS-094R1\runs\owner-run-v1\cold-exam\independent-exam-native.json`
- `NEXUS-094R1\runs\owner-run-v1\cold-exam\independent-exam-integrated.json`
- `NEXUS-094R1\runs\owner-run-v1\cold-exam\dynamic\dynamic.json`
- `NEXUS-094R1\runs\owner-run-v1\cold-exam\linguistic-retention-*.json`

## Interactive after a completed fit

Integrated route:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094R1\run.py --mode interactive --device cuda --fit-dir .\NEXUS-094R1\runs\owner-run-v1 --out .\NEXUS-094R1\runs\contact-integrated-v1 --route integrated
```

Native route:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094R1\run.py --mode interactive --device cuda --fit-dir .\NEXUS-094R1\runs\owner-run-v1 --out .\NEXUS-094R1\runs\contact-native-v1 --route native
```

Type `/quit`, `quit` or `exit` to stop. Try `My marker is amber.` then
`What is my marker?`.

## Cold reopen after interactive

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094R1\run.py --mode reopen --device cuda --fit-dir .\NEXUS-094R1\runs\owner-run-v1 --session .\NEXUS-094R1\runs\contact-integrated-v1\dialogue --query "What is my marker?" --out .\NEXUS-094R1\runs\reopen-v1.json
```

## Files

- `AGENTS.md`: release rules and immutability.
- `DIAGNOSIS.md`: comparison with NEXUS-015 and defects fixed from 094.
- `language094r1.py`: batched pointer-marginal supervision and vocabulary expansion.
- `lessons094r1.py`: enriched study plus unchanged 094 development/exam splits.
- `train094r1.py`: balanced batch training, raw-dev selection, strict calibration.
- `exam094r1.py`: cold exam adapter reusing 094 examination logic with R1 restore.
- `run.py`: owner entry point with pinned 093/094 historical sources.

No external LLM, runtime teacher, new dependency or automatic promotion is used.
