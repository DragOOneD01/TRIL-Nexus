# NEXUS-007 — James Bond (v0.7.0)

Knowledge Protection & Consolidation. Add typed contextual binding to the R6 HLR checkpoint, while testing retention of the R6 reasoning core and the R7 / 006 downstream interfaces. This is a controlled continual-learning experiment, not yet a unified general-purpose system.

## New task
Two perfect matchings over the same source/destination symbol sets, marked R and S, with different targets for every query. Both directions and both edge presentation orders are tested. R and S are public tokens in the relation and query; the answer is not in the query. Training sees 2–4 sources (4–8 typed edges); exam additionally sees 6 and 8 sources (12 and 16 typed edges). No symbolic inference.

## Arms
- BASE: R6 Soft Corrupt, no adaptation.
- FULL: all core parameters, new lesson only.
- REPLAY: same new batches plus old supervised examples (weight 0.5).
- DISTILL: REPLAY plus temperature-2 KL on every valid recurrent old step from the frozen original core (weight 0.5 in the overall objective).
- PROTECTED: DISTILL with token/position embeddings and blocks 0–1 frozen exactly; this is the R7 encoder interface. Remaining parameters may change. R7 and 006 modules are frozen in every arm.

Matched new batches and update counts, not matched wall time or total compute. Replay has extra forward/backward work; distillation has an extra teacher forward. Not EWC or Fisher protection. Original files are hash checked at entry and exit. Candidates are separate files, no automatic promotion.

## Curriculum and audit
Historical graph hashes are rebuilt through 006; all train/dev/exam and task domains are disjoint by untyped graph identity. Old replay uses new generated exercises with prior skill structure, not the current dev/exam. Exam includes prior one-hop associations (disjoint and overlap), composition in both directions up to 6 hops, coarse perturbation stress, graph reachability/distance, and frozen learned halting at budgets 3/7/15. Fixed graph inference at 15 included. Old competencies are evaluated through the candidate encoder, never a cached original encoder. Raw L0–L2 autoregressive tasks, exact historical exam replay, masks/other model variants, and autonomous recovery after wrong intermediate outputs are not assessed.

Dev selection: at most 1% previously correct final answers or complete traces lost per monitored stratum, and no new erroneous adaptive decisions. Among eligible checkpoints maximize new accuracy; step 0 is eligible. If no trained candidate qualifies, step 0 may be selected; all dev history remains in the report. Strict exam retention is a separate zero-loss indicator, not enforced via exam-based selection. Report changes, losses, gains, trace losses, new wrong answers (including prior abstentions), and step changes. In PROTECTED, graph predictions and step counts must match the baseline exactly. No exam-based promotion. Dev does not include unseen depths/sizes.

## Commands (PowerShell, each one line)
```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus007.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus007.py -v
& $py .\nexus007.py --device cuda --run .\runs\NEXUS-007
& $py .\nexus007.py --device cuda --run .\runs\NEXUS-007 --resume
```

Required checkpoint paths under `runs`: `NEXUS-005R6/soft_corrupt/selected.pt`, `NEXUS-005R7/frontier_deep/selected.pt`, `NEXUS-006/controller.pt`. SHA256 values and original 006 calibration are in `nexus007_reference.json`. `--audit-only` uses random tensors, not the trained checkpoints. `--small` uses random width-64 models for technical smoke only. Resume requires same options/device/version and resumes from evaluation checkpoints. Preserve existing `runs` directories. Report `NEXUS-007_report_*.zip` includes source, manifest, summaries and predictions, not checkpoint weights.
