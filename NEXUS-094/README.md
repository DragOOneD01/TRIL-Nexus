# NEXUS-094 owner run guide

NEXUS-094 starts from the NEXUS-093 owner-run selected checkpoint:

- `NEXUS-093/runs/owner-run-v1/step-2048.pt`
- SHA-256 `5af2dab7412c5fca57bb5368afa862c497f17c83666d44b513f612a051b77767`

The owner executes every functional command locally. All historical files are
read-only. Every output path must be a fresh child of `NEXUS-094/runs`.

## 1. Preflight only

Run from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode preflight --device cuda --updates 2048 --seed 940031 --out .\NEXUS-094\runs\preflight-v1
```

This prepares the splits under `preflight-v1/prepared`, runs the oracle/native
preflight and reverse transportability check, writes `preflight/summary.json`,
`summary.json`, `REPORT.md` and `results.zip`. Optimization does not start.

## 2. Full run (preflight + bounded training + cold exam)

Use a fresh folder name if `owner-run-v1` already exists:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode all --device cuda --updates 2048 --seed 940031 --out .\NEXUS-094\runs\owner-run-v1
```

The run prepares fresh splits under `owner-run-v1/prepared`, runs preflight,
trains up to 2048 updates with development milestones and calibration, then
launches the cold exam in a separate child process. It writes checkpoints,
`training.json`, `cold-exam/summary.json`, route-separated case files, dynamic
controls, retention files, `summary.json`, `REPORT.md` and `results.zip`.

Inspect at least:

- `NEXUS-094\runs\owner-run-v1\summary.json`
- `NEXUS-094\runs\owner-run-v1\training.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\summary.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\independent-exam-native.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\independent-exam-integrated.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\dynamic\dynamic.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\linguistic-retention-*.json`
- `NEXUS-094\runs\owner-run-v1\cold-exam\motivating-regressions.json`
- `NEXUS-094\runs\owner-run-v1\diagnostics.jsonl`

The expected status is determined by the actual gates; this release never
promotes automatically and never claims PASS from synthetic controls.

## 3. Interactive contact after a completed fit

Integrated route (default):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode interactive --device cuda --fit-dir .\NEXUS-094\runs\owner-run-v1 --out .\NEXUS-094\runs\contact-integrated-v1 --route integrated
```

Native route:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode interactive --device cuda --fit-dir .\NEXUS-094\runs\owner-run-v1 --out .\NEXUS-094\runs\contact-native-v1 --route native
```

Type `/quit`, `quit` or `exit` to stop. The dialogue journal is saved under
`<out>\dialogue`. For example, tell it `My marker is amber.`, then ask
`What is my marker?`.

## 4. Cold reopen check after an interactive session

Use a new JSON receipt path under `NEXUS-094/runs` (not a directory):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode reopen --device cuda --fit-dir .\NEXUS-094\runs\owner-run-v1 --session .\NEXUS-094\runs\contact-integrated-v1\dialogue --query "What is my marker?" --out .\NEXUS-094\runs\reopen-v1.json
```

The reopen mode loads the selected checkpoint and the existing session in a
new process and writes the resulting event and process id to the receipt file.

## 5. Optional separate modes

Train only after a preflight (prepared splits can be reused read-only):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode train --device cuda --updates 2048 --seed 940031 --prepared .\NEXUS-094\runs\preflight-v1\prepared --out .\NEXUS-094\runs\train-v1
```

Cold exam only from an existing fit and prepared folder:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode exam --device cuda --fit-dir .\NEXUS-094\runs\owner-run-v1 --prepared .\NEXUS-094\runs\owner-run-v1\prepared --out .\NEXUS-094\runs\cold-exam-v1
```

Resume requires extending the saved step, for example:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-094\run.py --mode train --device cuda --updates 2048 --seed 940031 --prepared .\NEXUS-094\runs\owner-run-v1\prepared --resume .\NEXUS-094\runs\owner-run-v1\step-1024.pt --out .\NEXUS-094\runs\resume-v1
```

## Files

- `AGENTS.md`: release rules.
- `AUDIT.md`: architectural/cognitive audit and 093 failure diagnosis.
- `STUDY.md`: study, `@claim`, sequence realization and calibration design.
- `PROTOCOL.md`: metrics, gates, budget, custody and interpretation rules.
- `IMPLEMENTATION_REPORT.md`: implementation summary, justification and limitations.
- `language094.py`, `lessons094.py`, `cognition094.py`, `train094.py`,
  `exam094.py`, `run.py`: NEXUS-094 implementation.

No external LLM, runtime teacher, new dependency or automatic promotion is used.
