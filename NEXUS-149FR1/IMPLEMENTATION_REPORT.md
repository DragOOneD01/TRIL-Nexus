# NEXUS-149FR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## Diagnosis of NEXUS-149F run

- Lexical dev (49): 28/49 = 57.1%; add 0/7, sub 0/7, mul 0/7 (number-word
  templates), div 6/7, fraction 7/7, units 7/7, multi_step 7/7.
- Non-lexical dev (196): 184/196 = 93.9%; overall dev 212/245 = 86.5%.
- Transfer probe (28): 17/28 = 60.7% because 12/28 probe items are add/sub/mul
  number-word templates; 0 wrong answers (verifier rejected 11 candidates).
- Training curve still improving at step 700/800 (best 86.5%, no early stop):
  undertrained char model for lexical number words.
- Calibration threshold = 0.0 because dev verified-wrong candidates = 0 (all
  dev wrong candidates were verifier-rejected), disabling confidence gate;
  GSM8K diagnostic had 1 accepted wrong answer (`div 8 3` = 8/3 vs gold 12,
  conf 0.794, quantities [3,8] matched).
- Gates correctly failed: after_transfer_accuracy_ge_0_80,
  active_abstentions_resolved_ge_0_80, gsm8k_diagnostic_no_wrong_answers.

## R1 fix

- `lexical149fr1.py`: independent train 700/dev 70/probe 28, seeds
  149711/149712/149713; prior 149F lexical hashes excluded via read-only old
  lexical module.
- `charmodel149fr1.py`: calibration policy changed to min(0.80, 5th percentile
  of dev verified-correct confidence), else 0.80; no architecture change.
- `run.py`: 1500 steps/eval 100, lexical dev summary, gate
  `confidence_threshold_active`, parent frozen 149E sha check unchanged,
  all historical/integrity/retention/discipline/GSM8K guards unchanged.
- `verification149f.py` reused read-only from NEXUS-149F.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149FR1\run.py --device cuda --out .\NEXUS-149FR1\runs\lexical-v1
```
