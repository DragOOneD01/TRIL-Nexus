# NEXUS-162A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

First model implementation after 160A audit + 161A curriculum/pointer audit:
test recovered 136R4 Factor136-style architecture (encoder + ConceptMemory +
pointer queries; no seq2seq decoder) on real teacher-language single-operation
math rows, with native composition/verification/execution and precision
calibration.

## Files

- `model162a.py`: question tokenization preserving 161A pointer token indices;
  token+`<num>` vocabulary; `ConceptMemory` operation prototypes;
  `FactorMath162a` encoder/query/pointer model (no decoder); feature builder
  from 161A audit labels; training loop (op/left/right CE, AdamW warmup/cosine,
  weight decay, grad clip, dev program-exact early stop/best restore);
  `propose` composing slot program from predicted op/pointers -> 151
  verification/native execution; `summarize` with threshold/active abstention;
  selfcheck.
- `run.py`: loads approved corpus/license, salt=NEXUS-158A split, exposed-50
  exclusion; verifies 161A concept audit; trains concept model; saves
  checkpoint/SHA/curves; dev-only precision calibration via read-only 158AR1;
  evaluates dev single-op, sealed full, sealed single-op diagnostic subset,
  exposed-50 full, SVAMP full observed regression; historical
  lineage/core/checkpoint/access/retention gates; full logs in REPORT/summary;
  no SVAMP/GSM8K training, official GSM8K sealed, no LLM/Colab; honest
  `protocol_gates_all_true` vs `capability_result`; `promotion = NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Single binary operation only (`add/sub/mul/div`, two quantity pointers); multi-
step/nested/frac_of not covered; sealed single-op subset is diagnostic only
(selected by curriculum program type, not runtime filter); full sealed/SVAMP/
exposed-50 metrics include multi-step rows; 136R4 100% was small formal
inventory, real-math transfer unproven; no promotion; human semantic audit
pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-162A\run.py --device cuda --license-ack --out .\NEXUS-162A\runs\concept-math-v1
```
