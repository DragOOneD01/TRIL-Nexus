# NEXUS-013D-A-R4 — Adaptive Semantic Investigation (0.13.7)

Goal: >=90% natural and counterfactual accuracy on fresh WordNet definitions. Experimental gate, not English mastery. Frozen R1 foundation, R2 direct prior and cognitive HLR/Frontier, frozen R3 verifier as baseline. Expanded lexical anchors use only R3 Train; all previous selected concepts are excluded from the new curriculum. No target synset ID or exam label passed into inference. Public WordNet relations remain retrievable; this tests dictionary-assisted classification, not unaided language comprehension.

## Method

- 5/10/16 candidate hypotheses, two modes each (gloss/linked), 15 nodes per graph plus negative probe, depth 12. Extra hypotheses explore alternate senses. Candidate enumeration and order are heuristic; actual graph construction and solve are skipped after halting. No cross-graph path concatenation.
- 48 features per class, 5,249 trainable parameters in the prefix verifier, initialized from the frozen R3 verifier with extra dimensions initially disconnected, training on prefix features and corrupted priors; replay from foundation Train. No-graph ablation. R3 baseline uses original lexical memory, initial five hypotheses and frozen verifier. New fixed5/10/16 controls share expanded memory and model. Thus R3 comparison measures combined changes, not isolated effect of one feature.
- Select checkpoint on Dev only (including foundation Replay Dev role retention), then calibrate confidence/margin and stability stopping on Dev to preserve fixed-final accuracy without losing any fixed-correct Dev examples. Selective mode calibrated at >=95% accuracy and >=50% coverage; abstain if no configuration qualifies. Raw adaptive returns a candidate at budget exhaustion, not a verified answer. Compare actual graph consultations with fixed full investigation. Forced prior swaps are separate evaluations (not necessarily all wrong). Exact BFS is audit only.
- PASS requires >=90% raw and macro accuracy both exams, >=80% in each class, >=95% selective accuracy, >=50% coverage, perfect foundation retention, >=90% on the previous controlled role challenge, >=99% graph accuracy, all negative probes, positive net recovery, <=5% deterioration among initially correct direct predictions, positive forced recovery, prefix replay parity, original file integrity, real WordNet and trained core. ADVANTAGE and EFFICIENCY are distinct gates.

## Fresh curriculum sizing

The previous examinations consumed most eligible Quantity concepts. Reserve up to 40 fresh Dev and 40 fresh Exam concepts per category with at least 8 each; then use up to 160 fresh Train concepts per category. Fail explicitly if a category has fewer than 24 eligible concepts. Training samples classes uniformly. No historical exam reuse. Actual split sizes and class counts are in the manifest. The same R3 controlled role challenge is used only as a regression, not novel evidence. The R3 checkpoint is warm-started only in real mode, never in the synthetic smoke.

## Local validation

118 regression tests (11 new), audit, synthetic 256-step smoke; 30/30 normal and counterfactual, 59/60 role, zero lost among the three initial correct normal predictions. Synthetic PASS False; calibrated selective policy qualified on the simple fixture, but no consultation savings because all fixture hypotheses fit the first budget. Actual R3 checkpoint warm-start logit parity measured on random feature tensors, max difference 0.0; original R1 checkpoint reevaluation 4480/4480. No local WordNet archive or CUDA validation.

## Run (PowerShell, single line)

```powershell
& $py .\nexus013dar4.py --device cuda --previous .\runs\NEXUS-013DAR3 --recursive-from .\runs\NEXUS-013DAR2 --foundation-from .\runs\NEXUS-013DAR1 --lexical-from .\runs\NEXUS-013DA --run .\runs\NEXUS-013DAR4
```

Audit `--audit-only`; synthetic smoke `--smoke --oracle-graphs --device cpu --steps 256 --run ./runs/r4-smoke`. No new dependency or network access. No promotion or resume. New run directory must not exist. Keep all earlier runs.
