# NEXUS-013D-ALI-R2 — Integrated Semantic Learning Investigation

v0.13.14. Experimental, no automatic promotion. This is not a new toy network.

## Run (PowerShell, from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus013dalir2.py --device cuda --audit-only
& $py .\nexus013dalir2.py --device cuda --run .\runs\NEXUS-013DALIR2
```

Expected earlier run directories: NEXUS-013DA, NEXUS-013DAR1 through DAR7, NEXUS-013DACL-FIX (override `--acl-run-name` if needed), plus the original 009 reference's cognitive checkpoints. The original verified WordNet archive defaults to `runs/NEXUS-013DA/wordnet_source.archive`; override `--wordnet` if needed. No network acquisition. Existing output directory is rejected. Previous checkpoints and curricula remain read-only. Source loader verifies hashes; every historical natural split through ACL is excluded from new natural Train/Dev/Exam. Historical Train only may be replayed. Rare classes lacking independent examples are omitted and explicitly block full PASS. No reuse of an old Exam as a new independent exam.

## Actual reuse and experimental arms

- R1 trained composition encoder (606,931 parameters), original R4 prefix verifier (5,249). Both plastic in candidate arms. R2 direct + R4 verifier as read-only reference, and untrained-in-this-stage R1 + R4 reference.
- R4 graph construction, trained HLR and Frontier loaded by the 009 reference loader, fixed rollout (not new neural training of the cognitive core). Exact distances only score the graph predictions, except explicitly flagged smoke mode. The same cached graph features are used across arms. R5 differentiable prior fusion recomputes probabilities from the current encoder, but graph retrieval remains discrete and precomputed. No claim of end-to-end gradient through graph retrieval.
- ACL restores model weights, optimizer state and CPU/CUDA RNG/sampler. ALI-R1 one-sided gradient projection is reused. JEPA/NCM not loaded.
- Static uniform replay vs static combined (targeted replay, weak-class sampling, projection) vs adaptive investigator. All receive the same number of attempted updates and both old/new gradient measurements. Targeting adds inference work. No new parameters. Defaults 384 attempted updates, 32 per block; adaptive compares two branches from the same state per round, and may continue from a temporarily degraded intermediate state. Adaptive proposal uses retention loss and observed gradient conflict; low-performing classes are selected from diagnostic Dev, but training examples are Train only. No arbitrary new cause discovery or trained investigator policy.
- Old foundation replay uses original R1 training examples with teacher distillation. Role replay uses only original foundation Train groups. Diagnostic and confirmation partition the fresh natural Dev by class and foundation Dev by group. No tuning on confirmation: choose best zero-loss diagnostic checkpoint, confirm once, otherwise restore original; save rejected proposal separately. Strict zero-loss is measured per prior-correct foundation and sampled role example, not merely aggregate score. Examination uses untouched natural examples, a gloss-swap challenge, separate controlled role probes, original foundation Exam, and a historical R4 Exam for behavioral retention only. All Exam features are constructed after training/selection.
- `diagnostic.json`: class/confusion analysis, exact surface token exposure (not a proof of unknown word meaning), graph category support (not a proof of correct semantics).
- `cartography.json`: observed activation differences and effective rank at the encoder's 96-channel head and verifier's 32-channel hidden layer. Top eight channels by standardized correct/error contrast on diagnostic Dev; zero interventions on separate confirmation data versus five random groups of same size. This establishes effects of these interventions only; not a full mechanistic circuit discovery. Channel ablations do not alter model parameters or drive automatic weight editing. `training.json`: per-block gradient cosine, negative cosine fraction, encoder/verifier gradient cosine, alternative actions, branches and selection/confirmation. No causal diagnosis from correlation alone.
- Evaluation is full-prefix (16-hypothesis maximum); no claim of R4 adaptive inference efficiency. Both selected and rejected-proposal checkpoints are exported; exam scores for the main arms refer to committed state. Proposal scores are also reported separately for transparency; they cannot change selection. No resume or automatic deployment.

## Promotion

90% natural and counterfactual, 90% macro, 80% minimum per represented class, all ten independent categories, 95% selective accuracy with 50% coverage, all foundation Exam answers correct and zero previous losses, 90% controlled role accuracy and zero losses versus initial, at most 5% degradation of initially correct natural answers, zero historical R4 semantic losses, positive forced-prior recovery, >=99% graph correctness, all negative graph probes correct, investigator commit, exact rollback, unchanged historical artifacts. ADVANTAGE separately requires +3 percentage points over every committed control and both proposed controls on same natural exam. Smoke cannot pass real-data/core criteria. A diagnostic effect or exact rollback is not evidence of educational success. LEARNING_GAIN separately means a committed investigator improves over initial, with foundation and role retention.

## Smoke

`--smoke` uses the real architecture but synthetic lexical examples and exact graph solver. Optional `--smoke-foundation PATH --smoke-verifier PATH` load educated R1/R4 weights for pilot only. `--audit-only` tests actual encoder and verifier gradients and deterministic rollback with random initialization. Neither is the real WordNet/CUDA run.

## Retrospective tool

`nexus013dalir2_retrospective.py --r1-report PATH --r2-report PATH --r4-report PATH --out PATH` verifies archived hashes, reconstructs all full-prefix R4 predictions from the recorded **neural** graph predictions (not oracle distances), and measures ablation on a separate half of the historical R4 exam. CPU only. Historical exam is never used for training or model selection. The published retrospective JSON is diagnostic evidence, not a new held-out result.
Optional smoke flags `--smoke-reference PATH --smoke-curriculum PATH` allow using the actual R2 direct checkpoint and full R1 controlled foundation curriculum. Natural examples and the graph solver remain synthetic/oracle; this does not authorize promotion.
