# NEXUS-153B

Sealed real-language zero-shot baseline on SVAMP (MIT, 1000 real arithmetic
word problems). Root TRIL-Nexus instructions apply; all earlier versions/runs
read-only.

- No training, no fine-tuning, no threshold/rule tuning on SVAMP; no external
  LLM; no GSM8K data (official test untouched; exposed 50 only audit
  contamination reference, not used).
- Uses frozen 152C raw-language evidence extractor + 152B J1-J8 justifier +
  frozen 151 slot proposal arm filtered by predicted evidence; native
  arithmetic execution/native agreement only for JUSTIFIED.
- Audits dataset hash against NEXUS-153A audit manifest, MIT LICENSE presence,
  zero exposed-50 overlap; ASDiv/MAWPS CSV folds in SVAMP repo not used/trained.
- Reports honest baseline metrics: correct, wrong, active abstentions,
  extraction schema validity, raw-top context, per-Type breakdown; per-case
  results store only question hash/id/results, no raw third-party question
  text; `promotion = NONE`.
- Historical lineage/core/checkpoint/access/native retention gates unchanged;
  `--limit` only for smoke and sets full-sealed-eval gate false.
- New outputs under `NEXUS-153B/runs`.
