# NEXUS-167R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Strict correction after 167R2: Stage L failed mastery (0.2539 < 0.40) but the
old runner still progressed to W/P/C. R3 isolates Stage L only, with no W/P/C
code path and no threshold relaxation.

## Files

- `stage_l.py`:
  - char vocab (letters + `<pad>`/`<mask>`), word normalization/encoding,
    single-mask all-position variant builder;
  - `MaskedCharGRU` (configurable emb_dim/hidden);
  - stable evaluation on every character position of every held-out word with
    bootstrap SE/95% CI and position strata;
  - legacy single-mask metric reproduction for comparison;
  - unigram + immediate-neighbour bigram context baselines trained from real
    train word types;
  - `train_arm`: masked-positions vs full-reconstruction objectives, Academy
    safe-step rollback + LR halving using `max(0.02, 2*SE)` tolerance, legacy
    ±0.01 would-rollback counter, checkpoints/logs;
  - selfcheck.
- `run.py`:
  - license-gated real ASDiv/MAWPS train split (same salt NEXUS-158A) and
    word-type split (10% heldout real words from train only);
  - runs three arms and writes per-arm/result JSON, diagnostic report/summary;
  - mastery threshold 0.40 unchanged; hard no-downstream boundary;
  - integrity/lineage/core/access/retention gates; no raw text; no LLM/Colab;
    official GSM8K untouched; `capability_result=PARTIAL` only if mastery passes
    else `FAIL`; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Stage L diagnostic only; heldout word types are real words held out within the
train corpus, not dev/sealed questions. If all arms remain below 0.40, do not
proceed or lower the threshold; inspect baselines/ceiling and redefine the
orthographic objective/metric in a new version first.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R3\run.py --device cuda --license-ack --out .\NEXUS-167R3\runs\stage-l-diagnostic-v1
```
