# NEXUS-166B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner-approved next step after 166A-4: actual learning of token embeddings and
a token→ConceptMemory projection on real words with real-language validation.
Fresh version folder; earlier models/runs/checkpoints read-only.

## Files

- `model166b.py`:
  - `TokenConceptProjection`: learnable concept prototypes + learned query
    projection with normalized cosine attention, learnable temperature,
    context projection, residual gate; diversity/orthogonality regularizer;
  - `ConceptMemorySeq2Seq`: bounded token-level seq2seq backbone (same scale
    as 164B) with encoder memory fused with ConceptMemory context; compatible
    `forward`, `generate`, `generate_with_confidence` interface for 157A
    extractor/eval;
  - `diagnose_concepts` / `concept_diagnostics`: aggregate attention and
    prototype geometry stats (no raw text);
  - `train_concept_extractor`: from-scratch real train-only training
    (AdamW/warmup/cosine/label smoothing/clipping), dev early stop/best restore,
    checkpoint save, parameter-delta tracking;
  - `load_concept_extractor`, `selfcheck`.
- `run.py`:
  - reuses read-only 164B shared evaluation/curriculum/calibration helpers and
    157A/152B/151 native runtime; same ASDiv/MAWPS train split `salt=NEXUS-158A`
    and same evaluation protocol for matched comparison;
  - trains 166B model with `--license-ack`; evaluates dev/sealed/exposed-50/
    SVAMP observed regression; dev-only precision calibration;
  - writes 164B comparison table/deltas, concept diagnostics, checkpoint reload
    verification on dev subset, training logs/curve/checkpoint/sidecar;
  - integrity/lineage/core/access 11/11/retention gates; no raw question text
    stored; protocol gates separate from `capability_result` (`PARTIAL`/`FAIL`);
    `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Silver evidence labels from train equations only, not human general semantic
annotations. Same split as 164B (sealed already observed in 164B lineage;
matched comparative evaluation, not a new seal). SVAMP/exposed-50 regression
only; official GSM8K untouched. Aggregate ConceptMemory diagnostics do not
prove human-interpretable concepts. Bounded single-seed pilot; no promotion;
human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166B\run.py --device cuda --license-ack --out .\NEXUS-166B\runs\conceptmemory-real-v1
```
