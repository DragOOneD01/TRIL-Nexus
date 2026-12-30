# NEXUS-148B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No network/model/training executed by coding agent.

## Files in `NEXUS-148B`

- `data148b.py` — official train URL, deterministic hash split (first 50 of
  7473 train rows), evaluator-only gold parsing, scoring/Wilson helpers.
- `route148b.py` — isolated child routes: NEXUS-136R4 parse/native probe and
  NEXUS-090R4 open-vocabulary dialogue (fresh session per problem); per-case
  status, latency, memory; no gold access.
- `run.py` — download/local train with SHA-256 provenance; writes
  `questions.jsonl` (id/question only), `evaluator-gold.json`,
  `diagnostic-manifest.json`, invokes routes, scores exact numeric, writes
  results/summary/report/archive; no test split access.
- `THIRD_PARTY_NOTICES_ADDENDUM.md`, `AGENTS.md`, `README.md`,
  `IMPLEMENTATION_REPORT.md`.

## Guardrails

No benchmark-specific rules/solver; no LLM/internet at evaluation; no training;
test split sealed; runtime never sees gold; results published honestly as
development-stage baseline; `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-148B\run.py --device cuda --allow-download --out .\NEXUS-148B\runs\gsm8k-v1
```
