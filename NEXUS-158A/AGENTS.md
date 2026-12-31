# NEXUS-158A

Return to the pre-René direct slot-program line, but learn the real-language
teacher distribution (ASDiv/MAWPS train corpus) instead of our synthetic
templates; SVAMP is observed diagnostic/regression only, never training or
selection. Root TRIL-Nexus instructions apply; all earlier versions/runs/
checkpoints read-only.

- `audit158a.py`: read-only distribution audit of our NEXUS-151 synthetic
  curriculum language vs real ASDiv/MAWPS train corpus vs observed SVAMP:
  word OOV against train vocabulary, lengths, quantity count distributions,
  operation/signature coverage, distinctive real-language words. No raw text
  stored, no training/inference.
- `calibration158a.py`: dev-only precision-targeted safety calibration; picks
  threshold maximizing accepted correct subject to accepted precision >=
  `--min-precision` (default 0.85), fallback abstain-all. Replaces 155A's
  permissive wrong<=correct threshold (which let 66 dev / 81 sealed wrong
  answers through).
- `run.py`: fresh salted split `salt=NEXUS-158A` from approved ASDiv/MAWPS
  train.csv (license ack); new isolated token-level direct slot-program model
  trained from scratch with train-only hybrid tokenizer (`min_freq=1`,
  numbers/number-words -> `<num>`), classical seq2seq recipe, dev-only early
  plateau stop/best restore; frozen pre-René 151 runtime (transparent quantity
  extraction, slot verification, stepwise planner/rollback/recovery, active
  abstention); one-pass sealed + exposed-50 regression + SVAMP observed
  regression; historical lineage/core/checkpoint/access/retention gates; full
  training logs in REPORT/summary.
- No training on SVAMP challenge/GSM8K; official GSM8K test sealed; no
  external LLM; no Colab/cloud; `promotion = NONE`; honest
  `protocol_gates_all_true` separate from `capability_result`
  (`PARTIAL`/`FAIL`). New outputs under `NEXUS-158A/runs`.
