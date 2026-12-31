# NEXUS-167R4 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Follow-up to NEXUS-167R3R2 Stage-L-only diagnostic: best arm reached 0.3525
(CI95 0.3246–0.3782) vs bigram baseline 0.3024 and threshold 0.40. R4 extends
capacity and training, and tests single-mask objective alignment, while keeping
the hard no-W/P/C boundary and threshold 0.40 unchanged.

## Files

- `stage_l_ext.py`:
  - loads R3R2 corrected Stage-L evaluation/baselines read-only;
  - `MaskedCharGRU` with configurable hidden/emb_dim/layers;
  - `_mask_single_batch` exact one masked position per word;
  - `train_arm_ext`: 2500-step default, objective options masked_positions /
    single_mask_positions, stable all-position eval + bootstrap SE/CI,
    statistically grounded rollback + LR halving, logs legacy ±0.01 audit;
  - selfcheck (base R3R2 checks + extended model/single-mask shape).
- `run.py`:
  - license-gated real train split salt NEXUS-158A, 10% heldout word types;
  - arms `bgru128_long`, `bgru256_long`, `bgru256_single`;
  - baselines, diagnostic JSON, report/summary/results.zip; NO W/P/C;
  - mastery threshold 0.40 unchanged; if reached capability PARTIAL else FAIL;
  - integrity/lineage/core/access/retention; no raw text/LLM; promotion NONE.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Stage-L-only; held-out word types are real words held out within the train
corpus, not dev/sealed questions. If extended arms still fail 0.40, do not
lower the threshold or add downstream stages; re-examine the orthographic
objective/metric in a fresh Stage-L-only version.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R4\run.py --device cuda --license-ack --out .\NEXUS-167R4\runs\stage-l-extended-v1
```
