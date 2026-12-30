# NEXUS-149FR1

Fix for NEXUS-149F PARTIAL_OR_FAILED: lexical underfitting + inactive
confidence threshold. Root TRIL-Nexus instructions apply; NEXUS-149F and all
earlier artifacts/runs are read-only.

- Diagnosis of 149F: lexical dev 28/49 = 57.1% (add/sub/mul number-word
  templates 0/7 each; digit-based skills high), overall dev 86.5% masked by
  base/para/comp; training curve still rising (best 86.5% at step 700/800);
  calibration threshold collapsed to 0.0 because all dev wrong candidates
  were verifier-rejected, leaving confidence gate inactive and allowing one
  GSM8K false accept (div 8 3, conf 0.794, gold 12).
- R1: expanded independent lexical curriculum train 700/dev 70/fresh probe 28
  with new seeds and all prior 149F lexical hashes excluded; 1500 char-model
  steps, eval every 100; calibration threshold = min(0.80, 5th percentile of
  dev verified-correct confidence), else 0.80; lexical dev reported
  separately; added gate confidence_threshold_active.
- Frozen 149E parent, verification149f, independent base/para/comp curricula,
  no GSM8K training/fitting, no benchmark rules, no external LLM, official
  GSM8K test untouched; retention/discipline/historical gates unchanged;
  `promotion = NONE`; human semantic audit pending.
- New outputs under `NEXUS-149FR1/runs`.
