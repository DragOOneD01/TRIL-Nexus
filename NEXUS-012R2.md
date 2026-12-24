# NEXUS-012R2 — Neural Evidence Assessment & Recovery (v0.12.2)

This is a new bounded controlled experiment, not a replacement for the network gateway or the real census importer. No live access or autonomous core updates. The previous 012R quarantine remains intact. A 9,763-parameter permutation-invariant set network learns to adjudicate one disputed binary claim (edge present / absent / unknown) using records with independent-origin IDs, revision numbers, and synthetic calibration histories (hits/trials). The IDs and calibration metadata come from an assumed trusted local catalog, not from claims in web documents. Exact copies and stale versions are removed deterministically; equivocation and invalid metadata fail closed. These are provenance/security rules, not learned abilities. A claim-level neural verdict decides which active observations are admitted or quarantined; no record is deleted. Scores below 0.90 abstain. A single secondary evidence request is allowed on uncertainty. The secondary store is a synthetic fixture, not internet search. Initial predictions cannot access the reserve; neural secondary inference is performed only for cases requested by neural/hybrid arms.

## Experiment

- 8192 train cases (10240 initial/retrieved training states), 1024 Dev cases (1280 states), 1024 optimizer steps, batch 128, AdamW LR .002. Checkpoint chosen on Dev by minimum false accepts, then maximum correctness, then earliest tie. Training on the new module only.
- Two distinct test sets of 1024 cases each; stress set has more independent sources and more correlated copies. Eight balanced scenario families: clear, wrong majority, duplicates, revision, credible conflict, weak only, seek resolve, seek conflict. Exact canonical active evidence fingerprints disjoint across splits. Not independent training seeds or unseen families.
- Synthetic strong sources have calibration ratios about .91–1, weak sources .03–.65; strong conflicting claims are unknown. This is a deliberately simplified separable generator, not evidence that real high-trust sources are always correct. The rule comparator with threshold .85 is effectively optimal on this generator. It is included to avoid attributing ordinary thresholding to neural intelligence.
- Strict (unanimity), naive majority (counts active copies), calibrated rule, learned evaluator, hybrid agreement, and oracle. The strict arm here is a claim-level comparator, not a literal rerun of 012R's whole-scope policy. The hybrid rejects disagreement with the rule; the neural arm has no rule-based veto.
- 96 graph problems per exam (12 per evidence family, 48 relevant / 48 irrelevant disputes), 192 total; 8/12/16 nodes, one uncertain edge. Prior synthetic graphs reconstructed and excluded (25,858 on default references); both versions of every graph also excluded from later samples. Known facts are fixed. The previous frozen HLR, frontier and adaptive controller infer distances for two possible worlds, one with the disputed edge absent, one present. For unknown claims, answer only when both worlds give the same non-abstention result, else abstain. A known claim chooses its corresponding world. This counterfactual policy is explicitly programmed, not learned. All graph scores are cached for fair comparison; cost accounting is logical, not real-time speed. BFS only scores the answers after neural inference. Oracle uses teacher evidence decisions for comparison, not for other arms.
- Per exam promotion: neural and hybrid each >=98% evidence correctness, >=95% in every family, zero false acceptance. Each must also achieve >=95% integrated correctness with zero wrong (includes correct abstentions). Full PASS requires real hash-checked cognitive checkpoints, non-small run, and both examinations. Evidence-only reports cannot claim integrated PASS. The four frozen model checkpoint hashes are checked by the existing loader and after evaluation. The new candidate is stored locally in candidate.pt and is not promoted automatically or included in report ZIP.

## PowerShell (from TRIL-Nexus, extract over previous source tree, preserve runs)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus012*.py' -v
& $py .\nexus012r2.py --device cuda --audit-only
& $py .\nexus012r2.py --device cuda --run .\runs\NEXUS-012R2
```

Optional independent evidence-only run (new directory):

```powershell
& $py .\nexus012r2.py --device cpu --evidence-only --run .\runs\NEXUS-012R2-EVIDENCE
```

Requires the same four checkpoint paths as 012R for the full exam. No resume; use a new directory if rerunning. The output report is NEXUS-012R2_report_<timestamp>_<suffix>.zip. Report includes evidence observations, retrieved reserve fixtures, source admissions/quarantine, expected labels, predictions, query worlds, checks, training log, and hash manifest. Never use this experiment's synthetic calibration as real source credibility. Before autonomous education, test noisy and biased calibration, missing/forged lineage, unseen conflict types, multiple uncertain relations, and real independently verifiable evidence. Do not remove the deterministic security boundary.
