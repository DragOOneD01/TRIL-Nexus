# NEXUS-149F implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## What this version adds

- `verification149f.py` — transparent verifier extended for lexical
  generalization: number-word quantity extraction (zero..twenty), explicit
  conflict guard for digit, number-word and both-form conflicts, structure
  coverage, quantity multiset with fraction alias, fraction invariants,
  calibrated low-confidence diagnosis; selfcheck included; no gold used.
- `lexical149f.py` — independent lexical/varied-wording general math
  curriculum: new owners/items, number words, singular/plural, distractor
  sentences without numeric words; train 280/dev 49/fresh transfer probe 28;
  disjoint from base/paraphrase/composition; probe excluded from train/dev.
- `charmodel149f.py` — character-level source encoder + prefix-program decoder
  (new isolated architecture/checkpoint), training loop with dev early stop,
  fail-closed runtime route (guards → parse/execution → verification →
  calibrated confidence), dev-only threshold calibration, tokenizer selfcheck.
- `run.py` — owner runner: selfchecks, frozen 149E parent hash check, parent
  OOV/signature checks, curriculum verification-clean check, before lexical
  transfer + retention baselines, objective formulation, char model training,
  dev calibration, after lexical transfer + base/paraphrase/composition
  retention, frozen 148B GSM8K diagnostic, 8 must-abstain discipline probes,
  historical integrity/access/native retention gates, report/archive, training
  curve CSV+SVG.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no benchmark-specific answer rules/parser/lookup/
hidden solver; official GSM8K test untouched; no external LLM; historical
artifacts read-only; new isolated checkpoint; `promotion = NONE`; honest
reporting of lexical transfer, calibration coverage/risk, retention, GSM8K
abstention/wrong answers and limits (char-level lexical generalization under
learned independent templates; unseen sentence patterns/multi-step planning
remain future work).

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149F\run.py --device cuda --out .\NEXUS-149F\runs\lexical-v1
```
