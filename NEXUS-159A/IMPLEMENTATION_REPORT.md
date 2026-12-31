# NEXUS-159A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Diagnose the ~70% dev plateau seen in 155A/158A: is it capacity, data, or
memorization/overfit? Controlled arms on the same salt=NEXUS-158A split as
158A: small capacity, large capacity, large + real-utterance lexical surface
augmentation; train-exact vs dev-exact curves; full logs in report.

## Files

- `model159a.py`: diagnostic trainer with configurable dim/heads/layers/ff;
  deterministic real-utterance lexical surface augmentation via char-fallback
  tokenization for 25% of in-vocab word types on duplicate training rows (same
  characters/spelling and same slot-program labels; no new templates); logs
  `train_exact_sample` (fixed 256 original real train rows) + `train_loss` +
  `dev_exact` + `dev_loss`; full train exact on original train rows after
  restoring best checkpoint; classical recipe AdamW warmup/cosine + weight
  decay + label smoothing + grad clip + early plateau stop/best restore.
- `run.py`: corpus/license/exposed-50 exclusion; same split as 158A; train
  tokenizer from real train only (min_freq=1); default arms `small_plain`,
  `large_plain`, `large_aug`; per-arm checkpoints/SHA/curves/results;
  dev-only precision calibration via read-only 158AR1 `calibration158a`;
  sealed/exposed-50/SVAMP observed regression; historical
  lineage/core/checkpoint/access/retention gates; full training tables in
  REPORT.md and summary.json; no SVAMP/GSM8K training; official GSM8K test
  sealed; no external LLM/Colab; honest `protocol_gates_all_true` separate from
  `capability_result`; `promotion = NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Same split as 158A; sealed already observed in 158A, so it is comparative
regression only, not unseen. Augmentation only changes tokenization surface
(word vs chars), not semantics or templates. No promotion; human semantic
audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-159A\run.py --device cuda --license-ack --out .\NEXUS-159A\runs\plateau-v1
```
