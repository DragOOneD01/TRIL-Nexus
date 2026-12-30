# NEXUS-149C implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## Files in `NEXUS-149C`

- `curriculum149c.py` — expanded independent general math curriculum generator
  (train 1400/dev 140; 149B exam frozen), hash exclusions, exact gold helpers.
- `math_model149c.py` — new small Transformer seq2seq model (token->prefix
  program), training loop with dev early stop, greedy decode and evaluator;
  exact arithmetic execution via fixed NEXUS-149BR1 math extension.
- `run.py` — owner runner: curriculum manifest/gold separation, training,
  checkpoint isolation/sha, exam/dev results, frozen GSM8K diagnostic recheck,
  historical access/retention/integrity gates, report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no test split access; no benchmark-specific rules;
no external LLM; historical artifacts read-only; new parameters/checkpoint
isolated; `promotion = NONE`; audit semantic uman în așteptare.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149C\run.py --device cuda --out .\NEXUS-149C\runs\train-v1
```
