# NEXUS-135 owner run guide

**Autonomous objective grounding — 3 implementations × 4 arms.**

## Implementations

- `L132`: frozen NEXUS-132 contract-v3 parser proposal; HRL Frontier reads
  native objectives from the proposal through the explicit narrow bridge;
  NEXUS-090 language recovery is suppressed for this implementation.
- `N090`: NEXUS-090R1/086R1 language proposal component; HRL Frontier
  recovery/native components; no NEXUS-132 proposal.
- `BOTH`: combines L132 and N090 proposals and passes both as advisory
  candidates to the same HRL Frontier.

## Arms

- `A`: raw utterance + memory, no injected proposal;
- `B`: raw utterance + memory + implementation proposal;
- `C`: raw utterance + memory + deliberately wrong proposal;
- `D`: independent objective supplied — NEXUS-134 reference access.

Correct expected objectives/answers are evaluator-only in A/B/C.  The runner
also executes the 11 real NEXUS-090R1 native access regressions and existing
native retention, and checks checkpoint/historical integrity.

No training; no optimizer updates; no old version rollback; no external LLM;
no deterministic objective router.  `promotion` remains `NONE`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-135\run.py --device cuda --out .\NEXUS-135\runs\objective-grounding-v1
```

If the output folder exists, use a fresh name such as `objective-grounding-v2`.
Outputs include `summary.json`, `grounding.json`, `probes.json`,
`native-access.json`, `retention.json`, `REPORT.md`, `diagnostics.jsonl`,
`manifest.json` and `results.zip`.
