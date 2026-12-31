# NEXUS-158A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

After 151/155A/156AR1 evidence and owner direction: return to pre-René direct
slot-program method, but learn the real teacher-language distribution
(ASDiv/MAWPS train) rather than our synthetic templates; use SVAMP only as
observed diagnostic/regression, never training/selection. 157A hybrid remains
untouched/unfinished.

## Files

- `audit158a.py`: read-only distribution audit: synthetic 151 nlsynth vs real
  ASDiv/MAWPS corpus vs observed SVAMP; OOV against train-only vocabulary,
  length/quantity/operation distributions, 151 signature coverage, distinctive
  SVAMP words; selfcheck.
- `calibration158a.py`: dev-only precision-targeted threshold calibration
  (`accepted precision >= min_precision`, default 0.85, maximize accepted
  correct, fallback abstain-all); selfcheck.
- `run.py`:
  - corpus/license hashes, exposed-50 normalized-hash exclusion;
  - fresh salted split `NEXUS-158A` (train/dev/sealed), splits manifest hash;
  - audit summary written to `audit-distribution.json`;
  - tokenizer155a vocab built from real train split only (`min_freq=1`);
  - fresh isolated token-level direct slot model trained from scratch via
    read-only 155A trainer/classical recipe (AdamW warmup/cosine, weight decay,
    label smoothing 0.05, grad clip, dev plateau early stop/best restore),
    checkpoint SHA + full curve (`lr`, `train_loss`, dev exact/loss);
  - dev-only precision calibration; one-pass evaluation sealed/exposed-50/
    SVAMP observed regression with raw-top/program-exact/per-type metrics;
  - historical lineage/core/checkpoint/access/retention gates; no GSM8K test/
    SVAMP challenge training/external LLM/Colab; full training logs in
    REPORT.md and summary.json; `capability_result` PARTIAL/FAIL;
    `promotion = NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Audit/SVAMP analysis is diagnostic only; new salted split is internal held-out
from the approved real corpus (not an external unseen benchmark; rows may have
appeared in different splits of earlier versions, but 158A trains from scratch
and never sees its own sealed split). License acknowledgement required for
ASDiv/MAWPS terms. No promotion; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-158A\run.py --device cuda --license-ack --out .\NEXUS-158A\runs\real-teacher-v1
```
