# NEXUS-153C

Real-language curriculum + training pilot on approved ASDiv/MAWPS source
corpus bundled in the local SVAMP checkout. Root TRIL-Nexus instructions apply;
all earlier versions/runs read-only.

- Scope: train a NEW isolated char→slot seq2seq model from scratch on
  rendered real-language questions/equations from
  `external/real-datasets/SVAMP/data/mawps-asdiv-a_svamp/train.csv` (not SVAMP
  challenge set; no SVAMP rows trained; no GSM8K data). Owner must
  `--license-ack` upstream license/provenance terms (ASDiv CC BY-NC etc).
- `real_curriculum153c.py`: renders placeholders with concrete numbers, maps
  prefix equations to slot programs, filters constant-literal/unsupported/
  invalid rows, deduplicates, excludes exposed-50 GSM8K diagnostic overlaps,
  deterministic hash split into train/dev/new sealed real eval; selfcheck.
- `run.py`: corpus manifest/license hash; trains new checkpoint with dev early
  stop + curve + SHA; calibrates confidence threshold on dev only; evaluates
  once sealed real split, exposed-50 diagnostic regression, and SVAMP observed
  regression; reports honest correct/wrong/active abstentions; historical
  lineage/core/checkpoint/access/native retention gates.
- No official GSM8K test access; no external LLM/hidden solver; no raw
  third-party question text copied into run artifacts; `promotion = NONE`.
- Gates: license ack, corpus validity, unique/disjoint splits, zero exposed-50
  overlap, training/curve/checkpoint, calibration active, sealed eval reported,
  sealed correct>=1, sealed wrong<=correct, regressions reported, integrity
  gates, no promotion. New outputs under `NEXUS-153C/runs`.
