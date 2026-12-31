# NEXUS-153A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Read-only audit/design; no downloads/training/
inference/network/official GSM8K test access executed by coding agent.

## Files

- `audit153a.py` — read-only scanner of `external/real-datasets` (JSON/JSONL/
  XML incl. SVAMP/ASDiv formats), hashes, LICENSE/README detection, normalized
  duplicates, answer parse rate, overlap with local synthetic prior and exposed
  50 diagnostic, design-doc validation; writes fresh `summary.json`,
  `datasets-manifest.json`, `REPORT.md` under `NEXUS-153A/runs`.
- `REAL_EVAL_PROTOCOL.md` — sealed independent real evaluation requirements,
  license/provenance/contamination rules, exposed-50 regression-only, official
  test sealed, no external LLM/remote oracle.
- `DATASET_CANDIDATES.md` — verified candidate notes (SVAMP MIT 1000 items;
  ASDiv CC BY-NC 4.0 2305/ASDiv-A 1218; MAWPS license to verify; AQuA/MathQA
  caveats; GSM8K exclusions; dataset lineage overlap warnings).
- `PLAN_153B.md` — zero-shot real-eval baseline then approved independent
  real-language curriculum/training; separate owner approval; gates.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No dataset download in script; external datasets gitignored/not committed;
official GSM8K test untouched; exposed 50 only contamination reference; no
training/inference; no external LLM/internet; `promotion = NONE`.

## Owner commands

Audit (fresh folder):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153A\audit153a.py --out .\NEXUS-153A\runs\real-audit-v1
```

Optional approved SVAMP clone (MIT; see DATASET_CANDIDATES.md):

```powershell
git clone --depth 1 https://github.com/arkilpatel/SVAMP "F:\Project Wall-E\components\TRIL-Nexus\external\real-datasets\SVAMP"
```
