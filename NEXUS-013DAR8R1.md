# NEXUS-013D-A-R8-R1 — Adaptive Gradient Homeostasis

Version 0.13.16. Research-only, no automatic promotion. Hypothesis: the large imbalance and local opposition of the three education gradients observed in R8 contribute to interference. R8 had only four batches; these observations are not causal proof. Use the actual 606,931-parameter R1 encoder and 5,249-parameter R4 verifier; no added parameters. R2 direct encoder and R4 verifier also form historical reference. HLR/Frontier unchanged; fixed discrete graphs use their trained checkpoints in real mode.

Five matched arms: static (sum of three gradients); global_replay (4x both retention gradients); balance (per top-level parameter group, boost each retention gradient toward 0.25 of new-gradient norm, capped at 16x and never amplify norms <1e-6); projection (project summed gradient onto two retention halfspaces); homeostasis (balance then projection). Projection solves the small active-set problem with zero fallback for degenerate cases; it is a local linear surrogate and not a guarantee of actual retention. Record cosine and norm of each proposed gradient, and cosine of actual AdamW update relative to each objective. Gradient clipping 1; AdamW, matched batch sampling, same step count, same initialization. GPU cost may differ. No freezing of semantic parameters. No NCM/JEPA. All arms complete budget to expose decay; best safe checkpoint chosen on Dev, one Confirm gate, otherwise exact rollback (weights, optimizer, RNG). Save proposed and unconstrained Dev-best states separately for diagnostic evaluation, not promotion.

Default uses exact ALI-R2 seed 131820 and source history through ACL-FIX, to reproduce the 960/320/320 historical benchmark without further depletion. If ALI-R2 run exists, check its curriculum hash and equality; otherwise matching is unverified. No Exam rows used for training or selection within this experiment; prior experiments have already examined this benchmark, so it is NOT fresh and cannot support promotion. Other seeds not necessarily independent of ALI-R2. Foundation Dev/Confirm split by scene group; roles from historical foundation Train and Dev; final foundation and role probes. Exam after all selections. CKA and effective rank on diagnostic Dev. All input checkpoints hash checked before/after; source manifest. No parameters added. PASS uses previous 90% language criteria, may be blocked by missing Body/Quantity; ADVANTAGE requires homeostasis >=3 pp over strongest control and R4, no counterfactual regression against static, exact foundation and relative role retention. LEARNING_GAIN independent of PASS. No promotion even if PASS. No forced-prior recovery comparison in this diagnostic (not a promotion exam).

PowerShell, from TRIL-Nexus:

```
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus013dar8r1.py --device cuda --audit-only
& $py .\nexus013dar8r1.py --device cuda --run .\runs\NEXUS-013DAR8R1
```

Defaults 384 updates per arm, 32 per block, batch 24. Existing run directories required as in ALI-R2 (including ACL-FIX). Run directory must not exist. Explicit --checkpoints if needed. Smoke only: synthetic graph solver, optional real semantic checkpoints via --smoke-foundation --smoke-verifier --smoke-reference --smoke-curriculum. No resume. Results include training.json (group gradient statistics), cartography.json, predictions.json, manifest.json, summary.json and candidate/diagnostic checkpoints. Full real CUDA test not executed here.

Optional disposable retrospective probe, deliberately re-splitting historical R4 Exam into 188 train / 187 probe definitions, and the 60 role examples into 30/30 by same-token pair. This uses recorded trained HLR/Frontier evidence, not live inference. It is not a new independent language exam, and no model weights are saved or transferred to main experiment. It does not tune the main experiment. `--reports` searches recursively and rejects ambiguous matches. Example:

```
& $py .\nexus013dar8r1_retrospective.py --device cpu --reports .\runs --out .\runs\NEXUS-013DAR8R1_retrospective.json --steps 32
```
