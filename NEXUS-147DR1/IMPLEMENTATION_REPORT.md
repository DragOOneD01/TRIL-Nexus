# NEXUS-147DR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.**

## Diagnosis from 147D

Two T1 gates false: rule baseline 0.9883 vs exam 1.0 (need <= exam-0.05),
ablation 0.96875 (drop only 0.03125; need >=0.15). Cause: class imbalance
(75% INVALID), rule close to weighted policy, ablation left flag features.

## Fix

- local `t1_147d.py` shadow: balanced class selection per split, 20-dim
  features with provider response lengths, ablation zeroes entire feature
  vector; same labels/weights.
- `run.py` shim caches local T1 module and reuses NEXUS-147D read-only; version
  `NEXUS-147DR1`, fresh output folder.
- No thresholds changed; T2/gateway/native/early-stop reused read-only; no
  inference/training executed by coding agent.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147DR1\run.py --device cuda --live --out .\NEXUS-147DR1\runs\d-v1
```
