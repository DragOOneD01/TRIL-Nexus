# TRIL-Nexus Reference Milestone — Pre-Seq2Seq Pure-TRIL Baseline (v1)

Saved on **2026-12-18** before testing the optional hybrid `seq2seq` synthesis layer (`NEXUS-037`).
All **53 protected files** are cryptographically anchored in [guard_manifest.json](guard_manifest.json).

## Validated Pure-TRIL Components (Zero LLM, Zero Generative Pretrained Model)
1. **Core `015IR3` + `005R6` Frozen Baseline**:
   - `runs/NEXUS-005R6/soft_corrupt/selected.pt` (SHA-256 `a9a9cd40...`)
2. **Promoted 2-Branch 1-Bit LittleBit-2 `HLR` (`NEXUS-033R1` — `PROMOTED`, 9/9 Gates `PASS`)**:
   - `runs/NEXUS-033R1-PROMOTED-B1/1797541202639727100/hlr_promoted_b2.pt` (SHA-256 `535198da...`, **`10.98 MB`** total, **`76.3×`** compression vs FP32 dense, exact `0.0` parity)
   - `005R6` Retention: `384/384 (100%)` clean, `380/384 (98.96%)` corrupt stress
   - Epistemic Exam: `285/288 (98.96%)` (`YES 96/96`, `NO 72/72`, `CONTRADICTION 71/72`, `UNCERTAIN 46/48`)
   - OOD 4-hop: `24/24 (100%)` | Order Invariance: `48/48 (100%)` | Counterfactual Flip: `32/32 (100%)`
3. **Validated General Bilingual Translator (`NEXUS-029` / `029R1` — `60/60`)**:
   - `runs/NEXUS-029-GENERAL-BILINGUAL/1797530382548572700/translator.pt`
4. **Unified Pure-TRIL Cognitive Engine (`NEXUS-036R1`)**:
   - `nexus036r1_unified.py` + `runs/NEXUS-036R1-UNIFIED-COGNITIVE/1797545712586647400/summary.json`
   - Owner stress: `2/2` | Offline logic: `4/4` | Parallel 4-provider ephemeral web (0 bytes persisted)

## How to Verify Integrity of This Milestone Anytime
```powershell
.\.venv-neural\Scripts\python.exe agent_handoff/version_guard_v1.py verify runs/MILESTONE_PRE_SEQ2SEQ_PURE_TRIL_v1/guard_manifest.json --root .
```
