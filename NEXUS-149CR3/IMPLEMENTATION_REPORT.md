# NEXUS-149CR3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## Root cause diagnosed in NEXUS-149CR2

- Exam/dev: `fraction` 10/10 and `multi_step` 10/10, but `add/sub/mul/div/units`
  mostly failed with `trailing program tokens` because `MathSeq2Seq.generate`
  kept decoding rows that already emitted EOS until the longest row finished;
  `_decode_row_ids` kept non-special tokens generated after EOS.
- E.g. target `sub 51 12` decoded as `sub 51 12 2`; `add 15 17` as
  `add 15 17 1 4`. Same issue inflated/dev lowered early-stop metric.

## Fix

- `math_model149c.py`: `generate` freezes finished rows at EOS; `_decode_row_ids`
  truncates at first EOS and drops PAD/BOS.
- `curriculum149c.py`: fixed 149CR2 copy (149BR1 fixed modules precede 149B).
- `run.py`: sets CUBLAS env before torch, asserts fixed module provenance, runs
  the same independent curriculum/eval protocol, writes `training-curve.csv`
  and `training-curve.svg` (pure stdlib SVG/CSV from dev logs only), adds
  `training_curve_written` gate.
- `curve149cr3.py`: CSV + SVG curve generator, no external dependency.

## Guardrails

No GSM8K training/fitting; no test split access; no benchmark-specific rules;
no external LLM; historical artifacts read-only; new checkpoint under fresh run
folder; `promotion = NONE`; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR3\run.py --device cuda --out .\NEXUS-149CR3\runs\train-v1
```
