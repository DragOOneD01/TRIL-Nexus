# NEXUS-012R5 — Autonomous Neural Investigation (0.12.5)

Freeze the four R9 checkpoints and the exact R3 evidence evaluator. Learn ONLY the investigation policy. Keep R4's robust conclusion aggregation and Dev-calibrated answer gate. All eight worlds remain available. No live internet, arbitrary source navigation, or autonomous weight updates to the cognitive core.

## Run (PowerShell)

Extract over the existing TRIL-Nexus directory; retain all runs. Commands from TRIL-Nexus:

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus012*.py' -v
& $py .\nexus012r5.py --device cuda --audit-only
& $py .\nexus012r5.py --device cuda --run .\runs\NEXUS-012R5
```

Exact R3 candidate required at `runs/NEXUS-012R3/candidate.pt` and same four frozen R9 checkpoints as R4. Hash checked on load and after the run. No resume: choose a new run directory on interruption. Diagnostic: `--small --oracle-worlds --pilot --device cpu --steps 512 --run <fresh-directory>` uses auxiliary trained R3-shaped evaluator and conventional world solver, never eligible for PASS. Small mode without oracle worlds may have no informative training states because the untrained core can produce constant answers; that is not a test of the educated core.

## Experimental protocol

Four equally sized 7,810-parameter investigators, trained separately: imitation of the R4 information-gain action; adaptive action-value regression from states along the analytical baseline path; recovery action-value regression from all 64 possible prefix states; no-gain ablation (same recovery training, four explicit gain features zeroed). Each learns with 768 updates and batch 128 by default. Per-arm Dev loss selects checkpoint. All state observations consist of already revealed neural/Bayesian prefix scores, public next-source metadata, remaining budget, current robust conclusion and sensitivity features derived from world predictions. Each of three claims has three reserve disclosures in a fixed order. The investigator may choose which claim to investigate next, or stop. It may not read the unrevealed claim or overwrite a source. The action-value targets use privileged training-only hindsight dynamic programming: correct terminal reward 1, wrong terminal cost 8, query cost .025, training acceptance threshold .85. This is supervised offline outcome learning, not online reinforcement learning. The hindsight policy is optimistic and not deployable.

Nine arms: invariant, round robin, random, algorithmic R4 gain, neural imitation, neural adaptive, neural recovery (primary fixed before exam), neural no-gain, hybrid (recovery with gain fallback). Diagnostic hindsight coverage computed separately with labels and future simulated observations, not a deployable arm. All arms use the same robust aggregation, and answer thresholds selected only on Dev for zero empirical errors, maximum coverage, then minimum queries. Also report equal gate using the algorithmic arm's Dev thresholds. Budget 0, 3 or 9. Stop below threshold means abstention. Per-claim limit and total budget enforced by code. Report forced irrelevant first query (only non-invariant problems with an irrelevant claim; charge it to the budget), paired retained/lost/gained correct responses; no forced labels available to policy. This is recovery from a wasted acquisition, not correction of a published answer.

384 training graphs, 128 Dev graphs, 192 graphs per exam, eight world predictions per graph. Exam 1 uses new cases in trained families; exam 2 uses two families withheld from investigator training and Dev (hidden_copies and misleading_history), stress source counts, and random additional directed edges. The older evidence evaluator has seen these families during its own training. Claim positions shuffled. Exclude 34,894 historical/pilot world graph hashes and 18,256 evidence fingerprints (counts audited locally); no graph hash reused between splits. R3 reconstruction logs public/latent digest distinction. Pilot seeds and fingerprints excluded from full run.

Primary checks in each exam: >=99% world accuracy; zero wrong primary answers across budgets and forced-query budgets; >=35% correct at budget nine; >=5 percentage point coverage gain over invariant; no false invariant; no budget violations. PASS additionally requires full educated checkpoints and zero Dev primary errors. ADVANTAGE requires PASS and Pareto improvement over the algorithmic baseline at budget nine in both exams, under individually calibrated AND common gate thresholds (no worse correctness, errors, or query count, at least one better). Counts are empirical, not a guarantee of zero risk. A negative result is retained; no retroactive tuning.

Reports include full evidence and truth for post-hoc scoring only, prefix scores, queried trajectories, calibrated/common-gate metrics, forced-paired metrics, hindsight coverage, model state dicts, hashes, and source. Prefixes and hypothetical worlds precomputed for fairness; a query is a logical disclosure, not a web request or latency measure. Four new alternative checkpoints in `investigators.pt`; only one would be used in a deployed system. No automatic promotion.

## Local validation

63 tests across 012–012R5 passed on CPU. Investigator shape audit passed. Historical exclusions reconstructed (34,894 graphs, 18,256 evidence fingerprints); R3 original exam public digests match, latent floating-point digests differ as in R4. Diagnostic CPU pilot (64 train, 48 Dev, 64+64 exam graphs, 512 updates/arm, auxiliary evaluator trained from scratch, oracle worlds): algorithmic 100 correct / 4 wrong / 24 abstentions, 270 queries; recovery 98 / 4 / 26, 155 queries; hybrid 100 / 4 / 24, 183 queries. No advantage verdict and no promotion. CPU with random cognitive weights did not have informative states for learning; full trained CUDA run not tested locally. No full historical regression or resume. Pilot report was created before the final two minor audit/advantage-verdict guard changes; these do not alter pilot trajectories or scores. No production checkpoint available in this environment.
