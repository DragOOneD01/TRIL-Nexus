# NEXUS-005R5 — Multi-Trajectory Neural Reasoning (0.5.6)

## Hypothesis and falsification
A shared frozen HLR model can produce complementary answers when its first latent representation is varied; an independent learned verifier may select better answers than a single pass. Alternative candidates alone are insufficient evidence. Primary comparison: eight trajectories + verifier against clean top-1 and single-pass top-8 + same verifier, on the overlap exam. Paired graph-cluster bootstrap (2,000 replicates) reports 95% intervals. A positive interval against both controls supports the hypothesis locally; otherwise the advantage is not established. Compare also exhaustive verifier over all 16 task symbols and best individual trajectory/model selected on Dev. If the exhaustive verifier matches/exceeds the multi-trajectory system at lower cost, the additional generator is not justified for this task. No general reasoning claim.

## Run
From TRIL-Nexus, merge this archive into the existing folder without deleting `runs`.

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py -m unittest discover -s tests -p test_nexus005r5.py -v
& $py .\nexus005r5.py --device cuda --run .\runs\NEXUS-005R5
& $py .\nexus005r5.py --device cuda --run .\runs\NEXUS-005R5 --resume
```

Default batch=8 problems, branch batch=2; `--parallel 1`, `2`, `4`, `8` changes execution grouping. Repeat original flags on resume; resume at completed model/verifier stages, not within a stage. `--checkpoints` specifies root containing previous experiment runs. Original files are read-only and SHA256-checked against the supplied R3-V/R4 reports. No checkpoint is included in this package. Required files:

- runs/NEXUS-005R3/refine_corrupt/selected.pt
- runs/NEXUS-005R3-V/seed_7/refine_corrupt/selected.pt
- runs/NEXUS-005R3-V/seed_2027/refine_corrupt/selected.pt
- runs/NEXUS-005R4/full_replay/selected.pt
- runs/NEXUS-005R4/delete/selected.pt
- runs/NEXUS-005R4/delete_replay/selected.pt

Smoke (random small generator, no cognitive conclusion):

```powershell
& $py .\nexus005r5.py --device cpu --small --groups 1 --train-groups 2 --verifier-steps 2 --run .\runs\NEXUS-005R5-SMOKE
```

## Protocol
- Shared FULL+REPLAY HLR, 18,335,776 weights, frozen; encoder runs once per problem batch. First trajectory is clean; remaining seven receive randomized coarse slots without replacement, then continuous mixtures of two distinct slots when slots run out. Random plan derived from seed + visible context/query/role; no true answer or target slot. Prefix pools K=1/2/4/8. This is controlled coarse perturbation, not recurrent multi-hop reasoning. Branch outputs are correlated.
- Controls: clean argmax and clean top-2/4/8 candidates from one forward; three independently trained R3 HLR seeds (forward only); two R4 deletion masks (both directions). Seed models and masks are evaluated sequentially on GPU, not loaded concurrently. No new generator training.
- Candidate selection: majority, confidence, confidence-weighted votes, independent learned verifier. The verifier is a 27,761-parameter embedding/MLP scorer with max pooling over relations. Trained on separate graphs for 768 steps with four candidate options (one labeled correct and three negatives, including hard graph negatives). At evaluation the candidate scorer sees graph, query role and candidate only. No hard-coded equality solver. It can itself learn direct association, hence explicit exhaustive 16-symbol verifier baseline. Candidate union and exhaustive verifier timings separate.
- Dataset: 4,800 verifier training questions, 2,160 Dev and 2,160 Exam. 14,086 prior graph hashes excluded, including R4 training/dev/exam. Graphs disjoint by split, graph order independent for identity. Exam 70 graphs, 10 per size/domain: disjoint 2/4/8 relations, overlap 4/8/12/16 relations. Each role has unique nodes; overlap across roles permitted, no ambiguous answer. Both directions, both edge orders. Verifier training smaller graphs only (disjoint 2/3/4, overlap 3/4/6). Test is single-hop contextual discrimination under distribution shift, not multi-hop.
- Metrics: selected accuracy, oracle/Pass@K (diagnostic only), distinct candidates, disagreements, repaired and damaged first answers, best single selected on Dev, per-role/domain/size. Oracle is never a selector. Seed ensemble inverse excluded from pooled comparison (untrained role).
- Runtime microbenchmark: fixed 128 mixed-domain exam inputs; K=8, parallel widths 1/2/4/8 and single pass; warmup before branch timing; report elapsed and CUDA peak. Candidate union and exhaustive verifier measured separately; not a fully fused end-to-end scheduler. Batch grouping numerical differences possible; argmax parity reported.

## Outputs
`NEXUS-005R5_report_<timestamp>_<suffix>.zip`: manifest, frozen source snapshot, per-model predictions/confidence/top8 and timings, Dev/Exam selections and metrics, graph bootstrap, verifier history. The local `verifier.pt` is retained outside ZIP. No answer used at inference. Selection is fixed prior to exam; best-single index only chosen on Dev.

## Limitations
Synthetic A–P task and explicit segmentation, one exploration seed by default, one verifier initialization; no claim of general reasoning or statistically independent trajectories. Seed ensemble and mask comparison are distinct from shared-model latent exploration. Only CPU smoke and random full-width audit performed in author environment; original trained CUDA checkpoints are on the user's machine. No guarantee of cognitive improvement or GPU speedup.
