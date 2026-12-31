# NEXUS-167 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner-required correction after 166B audit: real-language learning must follow
letters → words → phrases → composed phrases, respect Academy-style safe-step
rules, and test the rule that acquired competence helps acquire a new one.

## Files

- `curriculum167.py`:
  - deterministic train-only word-type split for Stage L;
  - silver equation-derived evidence-concept labels (19 concepts) for Stage W;
  - simple vs composed phrase split from train-only relation-count threshold;
  - concept metrics (exact set, micro/macro F1) and selfcheck.
- `model167.py`:
  - `CharOrthography` + `train_char_stage` (masked-character denoising,
    held-out word-type accuracy, safe-step rollback/LR halving);
  - `WordConceptModel` + `WordConceptMemory` + `train_word_stage` (real-word
    token embeddings + frozen letter features + token→ConceptMemory cosine
    projection; 19 concept labels; parameter deltas; checkpointing);
  - `PhraseConceptSeq2Seq` + `train_phrase_stage` (frozen Stage W memory,
    decoder-only training, safe-step rollback/LR halving);
  - `train_compose_stage` (Stage P initialization, 25% replay + KL/cosine
    distillation to frozen teacher, safe-history floor, rollback/LR halving);
  - phrase checkpoint save/load, word-state retention comparison, selfcheck.
- `run.py`:
  - stages L→W→P→C with saved/verified checkpoints and lineage;
  - Stage W no-letters and Stage P no-words controls; transfer gains reported;
  - final real-language validation dev/sealed/exposed-50/SVAMP with same
    157A/152B/151 runtime/calibration as 164B; read-only 164B comparison;
  - integrity/lineage/core/access 11/11/retention/license/split/no-text
    gates; protocol gates separate from `capability_result` (`PARTIAL`/`FAIL`);
    `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Silver equation-derived concept labels/stage subsets, not human general
semantics. No training on SVAMP/GSM8K; official test untouched; sealed split
already observed in 164B lineage. Stage mastery floors are declared task floors
(defaults CLI-configurable), not a universal 0.90 general competence claim.
Transfer control gains are empirical and reported honestly; structural reuse is
enforced by frozen stage checkpoints + Stage C replay/retention. Aggregate
diagnostics only; no raw third-party question text stored. No promotion;
human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167\run.py --device cuda --license-ack --out .\NEXUS-167\runs\staged-real-v1
```
