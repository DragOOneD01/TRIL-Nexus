# NEXUS-159A

Diagnostic for the ~70% dev plateau after 158A. Root TRIL-Nexus instructions
apply; all earlier versions/runs/checkpoints read-only.

- Same fresh split as 158A (`salt=NEXUS-158A`) for controlled comparison:
  train 2070 / dev 233 / sealed 271; sealed was already observed in 158A and is
  reported here only as comparative regression, not unseen.
- Three diagnostic arms (default all, selectable via `--arms`):
  - `small_plain`: dim=96, heads=4, layers=2, ff=192, real train only;
  - `large_plain`: dim=192, heads=4, layers=3, ff=512, real train only (158A
    capacity);
  - `large_aug`: same large model + real-utterance lexical surface augmentation:
    duplicate real train rows with deterministic char-fallback tokenization for
    25% of in-vocab word types. Exact same spelling/characters and same slot
    program labels; no new templates/semantics; train-set only.
- Logs per eval: `train_loss`, `train_exact_sample` (fixed 256 real train
  rows), `dev_exact`, `dev_loss`, `lr`, `stopped`; full train exact on original
  train rows at best checkpoint. Same pre-René 151 runtime (transparent
  quantity extraction, slot verification, stepwise native planner, active
  abstention). Dev-only precision-target calibration (default >=0.85) via
  read-only 158AR1 calibration module.
- Evaluates sealed + exposed-50 + SVAMP observed regression per arm; writes
  full logs/curves/results per arm; historical integrity/core/access/retention
  gates; no training on SVAMP/GSM8K; official GSM8K test sealed; no external
  LLM/Colab; `--license-ack`; honest `protocol_gates_all_true` separate from
  `capability_result` (`PARTIAL`/`FAIL`); `promotion = NONE`. Outputs under
  `NEXUS-159A/runs`.
