# NEXUS-147B-2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no network,
training, inference or evaluation executed.

## Files in `NEXUS-147B-2`

- `gateway147b2.py` — NEXUS-012-style allowlisted public HTTPS gateway
  (Wikipedia/Wiktionary/Wikidata/Datamuse), provenance/raw hash/snapshot.
- `early_stop147b2.py` — reusable dev-only early-stop tracker + selfcheck.
- `t1_147b2.py` — T1 evidence packs, synthetic trust contract, small
  EvidenceAdjudicator, dev early-stop training and offline exam eval.
- `native_aggregate147b2.py` — new versioned `aggregate_total` evaluator +
  selfcheck; historical core untouched.
- `t2_147b2.py` — bounded phrasing curriculum, small QueryIntentNet, dev
  early-stop training, `build_exam_cases`, owner extraction schema.
- `run.py` — owner entry: inventory, live/snapshot acquisition, T1/T2 training
  with early stop, offline exams, native gates, taxonomy/report/archive.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- No external LLM, no arbitrary URL/scraping, no synthetic fallback for live
  network failures; snapshot mode separated and provenance UNKNOWN.
- New small model checkpoints isolated under run folder; historical
  checkpoints/core read-only and hash-checked; no training of historical core.
- No hardcoded answers; T1 labels declared synthetic trust contract; T2 native
  operation versioned extension and learned intent module, explicit owner
  schema only.
- Early stop dev-only target 1.0 patience 2 restores best dev state.
- `promotion = NONE`; human semantic audit pending.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output, live):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-2\run.py --device cuda --live --out .\NEXUS-147B-2\runs\b2-v1
```
