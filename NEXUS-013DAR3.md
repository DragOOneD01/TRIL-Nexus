# NEXUS-013D-A-R3 — Epistemic Semantic Reasoning (0.13.6)

## Cognitive Reuse First

- Actual frozen checkpoint reuse: 013DAR1 `composition.pt` (contextual encoder), 013DAR2 `direct_candidate.pt`, 007 HLR and 005R7 Frontier via the existing 013DAR2 solver; 006 fixed rollout machinery. Original checkpoints are hash-checked and never updated.
- Multiple sense/head hypotheses (005R5 principle), separate bounded graphs, retrieval of known concepts (010 principle), evidence adjudication and error recovery (008/012R6 principles). These use new task-specific features and weights; the older verifier weights, 010 synthetic-key index, and 012R6 world scorer are **not** used directly. 006 controller is loaded by the existing loader but fixed rollout is used. REPLAY applies to the new verifier, not the frozen encoders; the foundation checkpoint is retained separately, not automatically routed for general language.
- R2 gloss and linked graphs often mix competing heads. R3 runs up to five hypotheses in separate gloss and linked graphs (15 nodes each, one negative probe, depth seven). Each branch has its own cap. No cross-branch path concatenation; no guarantee of exhaustive dictionary exploration.
- The verifier is a shared 24-feature 48/24/1 MLP, trained on fresh lexical examples with clean and perturbed direct priors. Features include lexical overlap, position, span, simple negation and boundary cues, reachable classes, path distances, ambiguity, graph truncation and the two frozen semantic priors. Cues are not POS tags. Gloss and linked paths share WordNet provenance; agreement is not independent certification. No target synset ID, gold label or exact solver distance is passed to the policy. The train label is used for supervision only. Calibration is Dev-only and may reject all answers.
- Controls: original direct candidate, frozen foundation prior, R2 hybrid on the same fresh exam, fixed evidence rule, identical learned verifier without graph features, learned verifier with graph features, calibrated selective policy. The latter is not a universal safety guarantee. Test both original and definition-swapped examples; perturb the direct probability vector by swapping top with a different class, independently of gold. Count corrections, wrong changes and abstentions separately. Raw selected policy (rule/neural) is chosen on Dev.
- All historical DA/R1/R2 IDs, selected words, exact masked glosses and existing anchor IDs excluded from new curriculum. Anchors restricted to historical training rows and teacher roots. R2 lexical memory reconstructed and checked. WordNet data hash checked. Fresh split balanced, up to 1600 Train, 400 Dev, 400 Exam; size may shrink due to exclusions. No network. Source labels are used for split construction and scoring, not text inference. WordNet category classification is narrower than English understanding.
- PASS: real source and trained graph core; fresh split; >=99% graph accuracy, all negative probes correct; selected raw normal >=65%, swapped >=60%; selective normal >=90% accepted precision and >=30% coverage; frozen foundation 100% on previous fundamental exam; natural and injected net recovery positive; original inputs unchanged. ADVANTAGE: learned graph verifier exceeds direct, R2 hybrid, fixed rule and learned no-graph ablation by >=3 percentage points on normal exam and does not degrade counterfactual direct accuracy. No automatic promotion. The frozen R2 direct retention is reported separately (it previously lost six answers).

## Run (PowerShell; one command per physical line)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p 'test_nexus013*.py' -v
& $py .\nexus013dar3.py --device cuda --audit-only
& $py .\nexus013dar3.py --device cuda --previous .\runs\NEXUS-013DAR2 --foundation-from .\runs\NEXUS-013DAR1 --lexical-from .\runs\NEXUS-013DA --run .\runs\NEXUS-013DAR3
```

Run directory must be new. No resume. Synthetic CPU smoke (not evidence of trained cognitive performance):

```powershell
& $py .\nexus013dar3.py --device cpu --smoke --oracle-graphs --steps 256 --run .\runs\NEXUS-013DAR3-SMOKE
```

Output `semantic_verifier.pt` and `NEXUS-013DAR3_report_*.zip` (includes per-hypothesis evidence and graph audits). Full real WordNet/CUDA run must be executed with local checkpoint files; CPU smoke uses random semantic priors and exact graph solver. Preserve previous run directories.

Additional independent diagnostic: 30 paired role reversals (60 controlled definitions), with identical token multiset per pair and reversed semantic head, across three phrasings. Reported separately; never used for fit, Dev selection, or PASS. The five-hypothesis cap reserves slots for distinct positions and alternative senses, rather than exhausting the budget on five different words.

The verifier and its no-graph ablation receive the same replay: up to 480 examples (24 per category per level) from the earlier relations/composition **Train** splits and up to 120 from their **Dev** splits. Each update samples 48 fresh lexical examples and 16 replay examples, with clean/perturbed direct priors in both pools. Selection prioritizes natural Dev accuracy, using replay Dev accuracy only to break ties. The old exam and the new role diagnostic are never replayed. This extends REPLAY to the new verifier, while both earlier semantic encoders remain frozen.
