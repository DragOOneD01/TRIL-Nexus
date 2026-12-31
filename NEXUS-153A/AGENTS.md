# NEXUS-153A

Read-only real-language data & evaluation audit/design. Root TRIL-Nexus
instructions apply; all earlier versions/runs read-only.

- Does NOT download datasets, train, infer, access official GSM8K test, or
  modify historical artifacts. External datasets live under gitignored
  `external/real-datasets/`; no third-party data committed.
- Audits locally supplied datasets: files/hashes, LICENSE/README presence,
  JSON/JSONL/XML record extraction, counts, duplicates, answer parse rate,
  overlap with local synthetic prior (151 nlsynth, 152B/152C eval/gap) and
  exposed 50 GSM8K diagnostic (contamination reference only).
- Docs: `REAL_EVAL_PROTOCOL.md` (fresh sealed independent real eval rules,
  exposed-50 regression only, official test sealed), `DATASET_CANDIDATES.md`
  (SVAMP MIT 1000 items; ASDiv CC BY-NC 4.0 2305; MAWPS/AQuA/MathQA caveats;
  GSM8K exclusions), `PLAN_153B.md` (zero-shot baseline then independent
  real-language curriculum; separate approval).
- Checks: read-only audit, design docs present, prior hash baselines present,
  no training/inference, no official test access, scripts don't download
  data. `dataset_present` reported honestly; if none, place approved dataset
  clone then rerun. `promotion = NONE`.
- New outputs under `NEXUS-153A/runs`.
