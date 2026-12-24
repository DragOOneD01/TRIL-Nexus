# NEXUS-012R4 — Epistemic Reasoning & Recovery (0.12.4)

Freeze the exact R3 candidate (hash bound to the 184401 report) and the four R9 cognitive checkpoints. No training. Synthetic evidence only; no internet. Preserve all eight worlds, aggregate probabilities by conclusion, and select evidence by estimated expected information gain about the conclusion. Probabilistic answers are not logical certainties. Model probabilities are treated as conditionally independent for the product; robust sensitivity analysis uses both neural and Bayesian scores and logit temperature 2, not a formal confidence bound. The two estimators share evidence and are not independent witnesses.

## Run (PowerShell)

From TRIL-Nexus, extract over the existing code without deleting runs. The R3 hotfix is included. All other previous files are byte-identical.

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus012*.py' -v
& $py .\nexus012r4.py --device cuda --audit-only
& $py .\nexus012r4.py --device cuda --run .\runs\NEXUS-012R4
```

Expected checkpoint: `runs/NEXUS-012R3/candidate.pt` (exact SHA256 in reference JSON). If the fixed run was made under a different directory, copy that exact candidate to this path only if its hash matches. The four R9 checkpoints remain unchanged. No resume; choose a fresh run directory if needed. No checkpoint is saved by R4.

## Protocol

Mixed normal/stress Dev: 256 graphs, 768 evidence cases. Two fresh exams: 192 graphs and 576 evidence cases each. Three disputed edges, eight worlds per graph. 384 exam graphs, 3,072 world inferences, 6,912 strategy/budget evaluations. Six arms: R3 hard neural, unconditional invariant, soft round robin, soft targeted, Bayesian targeted, robust targeted (primary). Budgets: 0/3/9 additional source disclosures per graph, at most three per claim. Threshold grid selected on Dev only, zero empirical errors and maximal coverage, then least queries. Diagnostic historical failure from R3 excluded from calibration and exam. Historical graph exclusion uses 27,854 graph hashes; evidence exclusion reconstructs 14,336 R3 cases. R3 exam public digests checked exactly; latent float digests logged, not silently equated across OS. Train/Dev original public digests unavailable; reconstruction by seed only.

Primary checks in each exam: >=99% world accuracy; zero wrong answers at every budget; >=35% correct at budget nine; >=10 percentage point gain in correct answers over unconditional invariant; zero false invariant; no actual world excluded; no budget violations. Dev must also have zero wrong answers for primary arm. A failure is an experimental result, not a reason to tune on exam. Zero errors on finite samples is not a guarantee of zero risk. A solver mistake can produce a false invariant, which is tracked explicitly.

Reports include full raw synthetic evidence, cached scores and trajectories, per-arm outputs, source/checkpoint hashes, and historical diagnostic. Cached future scores are never read by the policy before their logical purchase; precomputation is not a measured network or runtime speedup. Revisions are changes to tentative conclusion, not necessarily corrections of already published answers. The policy is explicitly programmed, not trained. No arbitrary web ingestion, evidence search, or autonomous education.

## Local validation

50 tests across 012–012R4 passed on CPU. Audit and reduced end-to-end runs with random weights and with a conventional oracle-world solver executed successfully. Both reduced runs report PASS False by design (not educated full-system tests). Historical exclusion reconstructed; cross-platform full digests differ due to latent float values but all 4,096 original exam public cases match exactly. CUDA/full educated experiment not run locally; checkpoint files were not in the report. No full historical regression or resume validation.
