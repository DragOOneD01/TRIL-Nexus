# NEXUS-155A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Motivation

After 153CR2/153CR3R1/154A the transformer learned some real mapping (sealed
raw top correct 105/243, program exact 98/243 in 153CR3R1) but plateaued on
dev exact (~0.32 best at step 2200, down by 2600) and stayed unsafe
(153CR3R1 sealed 74 correct / 49 wrong / 120 abstain; SVAMP 48/308/644;
exposed-50 0/14/36; 154A showed pre-René frozen 151 is far worse on the same
sealed split). This version targets training recipe, not new benchmark rules.

## Changes

- `tokenizer155a.py`:
  - deterministic word/char hybrid tokenizer built from train split only;
  - digits and number words (q151.NUMBER_WORDS) -> single `<num>` token,
    preserving quantity occurrence order for slot q0..qK;
  - frequent tokens (`min_freq=2`) + character fallback (`c:<char>`) for OOV;
  - selfcheck checks number-token count equals extraction, vocab ids valid,
    determinism.
- `tokenmodel155a.py`:
  - fresh isolated `CharMathSeq2Seq` token-level model with dim=192, heads=4,
    layers=3, ff=512, dropout=0.2;
  - classical training recipe: AdamW lr=0.0008, linear warmup 300 then cosine
    decay to 1e-5, weight decay 0.01, label smoothing 0.05, grad clip 1.0,
    batch 32, default 6000 steps, eval every 250, dev-only plateau early stop
    (patience 6 evals, min 500 steps) and restore best state;
  - token-level evaluation reusing frozen 151 transparent quantity extraction,
    slot verification, stepwise native planner/rollback/recovery and active
    abstention; numeric equality; raw top/executable/program-exact metrics.
- `run.py`:
  - uses read-only 153CR3R1 salted split (`salt=NEXUS-153CR3`) and dev-only
    safety calibration; same corpus/license/exposed-50 exclusions;
  - evaluates sealed split once, exposed-50 regression, SVAMP observed
    regression; writes full training curve with lr/train_loss/dev exact/dev
    loss;
  - historical lineage 149fr1/150/151, core, checkpoint, native access 11/11,
    native retention gates; no Colab/cloud/LLM; official GSM8K test sealed;
    no raw third-party question text; `--license-ack` required;
  - reports `protocol_gates_all_true` separately from `capability_result`
    (`PARTIAL`/`FAIL`), `promotion = NONE`.

## Limits

Same approved local corpus and GTX 1060 budget; no external LLM/Colab; new
tokenizer/model trained from scratch (not warm-started from char vocab 151);
sealed split is a held-out split from the approved corpus distribution, not an
external benchmark; SVAMP/exposed-50 are observed regression only.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-155A\run.py --device cuda --license-ack --out .\NEXUS-155A\runs\token-recipe-v1
```
