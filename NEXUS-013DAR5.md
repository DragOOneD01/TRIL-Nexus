# NEXUS-013D-A-R5 — Adaptive Semantic Plasticity (0.13.8)

Experimental; no automatic promotion. Cognitive Reuse First and Plasticity First. The original checkpoints are read-only; candidates may adapt. Do not copy candidate checkpoints over the originals.

## Design

R4 diagnostic (historical exam only): count whether the correct class was reachable among predicted graph paths, with a successful negative probe. This is coverage, not proof the class was justified by the definition. Historical exam labels never enter fitting or Dev selection.

All arms start at the same R2 direct semantic encoder and R4 verifier; foundation R1 is a frozen teacher/reference and a feature source. `r4` is an unmodified baseline. `frozen` retrains only the verifier; `semantic` adapts all direct encoder and verifier weights; `selective` adapts the contextual layer, attention pooling and classifier head plus verifier; `cognitive` adapts HLR/Frontier through separate graph endpoint supervision and typed/compositional replay, then fits the verifier; `full` uses that same adapted HLR/Frontier and adapts the full direct encoder and verifier. Controller and old recovery verifier are unchanged. No new parameters or SNI/growth in this phase. Selection is from Dev only. Retention of the fixed foundation branch is not used as a substitute for testing the adapted encoder.

Semantic CE gradients flow through the R4 verifier's soft prior features into the encoder; hard class flags, lexical retrieval and graph building are discrete. Cognitive optimization is stagewise, NOT end-to-end semantic gradient through graph construction. HLR and Frontier are trainable in the core candidate; auxiliary supervision uses public edge endpoints, not category labels. Replay uses new typed/compositional samples of known task families. Core validation/exam uses NEXUS-007 retention suite on separate graphs (historical exclusions through 009), including typed, old trace clean/corrupt, and graph fixed/learned budgets. This is a bounded regression, not the complete historical recovery/epistemic suite. A positive result is not approval for deployment.

Fresh WordNet uses a new seed, excludes all prior selected IDs/headwords/glosses and teacher root IDs, allows short glosses (minimum 5 bytes) to address scarcity. If 16–23 eligible entries remain, reserve 8 Dev and 8 Exam and rely on historical Train replay. If fewer than 16 eligible entries remain for a category, it is omitted from fresh Train/Dev/Exam and `all_ten_fresh` prevents PASS. Historical Train replay is balanced (up to 40/class); old R4 Exam and old role challenge used only as regression. No new lexical anchors beyond R4. Counterfactuals swap definitions across represented classes. Fixed prefixes are precomputed for matched evaluation; adaptive outcomes are simulated from saved prefix probabilities; no online efficiency claim. Core candidate is trained once and shared by cognitive/full for a controlled factorial comparison. No core modification with `--semantic-only`.

## Run (PowerShell, single lines)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus013*.py' -v
& $py .\nexus013dar5.py --device cuda --audit-only
& $py .\nexus013dar5.py --device cuda --run .\runs\NEXUS-013DAR5
```

Defaults read existing run folders under `runs`: 013DA, 013DAR1, 013DAR2, 013DAR3, 013DAR4 and original 009 checkpoints. Override with `--lexical-from`, `--foundation-from`, `--recursive-from`, `--epistemic-from`, `--previous`, `--checkpoints`, `--wordnet`. Default 512 semantic updates per arm, 64 core updates. Start smaller with `--semantic-only` and a distinct output directory if desired; no cognitive comparison in that mode. New run directory must not exist. No resume. Synthetic `--smoke --oracle-graphs --semantic-only --device cpu --steps 8` is a technical test, never a PASS.

## Acceptance

90% natural and counterfactual, 90% macro, >=80% each fresh class, all ten fresh classes, >=95% selective accuracy with >=50% coverage, perfect foundation retention, >=90% role retention (old and new contrast probes), <=5% deterioration against both the candidate prior and the R4 baseline, net-positive forced-prior recovery, >=99% graph accuracy, zero negative-probe failures, no baseline-correct cognitive losses for plastic core candidate, Dev eligibility and intact originals. No promotion without separate approval and complete historical regression. `ADVANTAGE` means >=3 percentage points over R4 on the same fresh normal exam; does not imply PASS.

Report includes candidate checkpoints, diagnostic, curriculum, Dev selection, per-case predictions, core retention and source/output hashes. The original core/head do not change; the candidate is only written to the new run.
