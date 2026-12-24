# NEXUS-009 — Integrated Cognitive Examination (v0.9.0)

Freeze the four trained checkpoints: 007 replay core, R7 frontier head, 006 controller, 008 verifier. No training, threshold tuning, or parameter scaling. Exact checkpoint SHA256 pins come from the supplied 006–008 reports. The source manifest of 008 is verified; historical datasets are reconstructed and hash-checked. The old files are not changed.

## Examination

Two deterministic, disjoint exam replicas (seeds 120927 and 1120930), both at width 1024/rank 128. 24,386 historical graph hashes excluded. New typed, untyped and graph-search cases generated via previous curricula; new mixed graph pairs use an independent generator. The mixed full typed graph and route graph must belong to the exam hash partition; each untyped relation slice is also checked for exact historical/new-graph exclusion, but not required to belong to the exam hash partition. This is exact graph disjointness, not disjointness of all isomorphic topologies or subgraphs.

| Per replica | Question presentations |
|---|---:|
| Typed association | 736 |
| Untyped association and composition | 1,056 |
| Graph search and halting | 640 |
| Untyped recovery | 256 |
| Mixed integration | 256 |
| Total | 2,944 |

- Retention: 5,408 records/replica (typed, old clean/stress, graph fixed/learned at 3/7/15). Includes low-budget wrong/abstain audit. Fresh proficiency, not a paired comparison against previous checkpoint on the same questions.
- Recovery: R8 policy comparison on fresh graphs; 51 configurations, 13,056 records/replica. Uses R8 all-state precomputation, costs reported separately.
- Mixed integration: 64 distinct graph pairs/replica, two questions each, both edge orders. 8/16 symbols, 3/6 typed operations; disjoint and overlapping roles, R/S both used in each program, 50% reachable/unreachable route goals. Separate directed route graph has 16 nodes. New overlap family may contain up to 32 typed edges (OOD). A committed wrong symbol is passed to the next operation. The same initial trajectory is used across policies. A verifier audits each transition, optionally rolls back and repairs the suffix; only the inferred endpoint enters the graph-search stage. Gold path and gold distance are unavailable to inference. Joint score requires both the exact typed trace and the correct route answer. Explicit routing filters edges by the requested relation before verifier scoring; no symbolic edge lookup. Graph search is the learned-transition/fixed max-product operator from R7.
- Mixed configurations: clean/single/double injection times accept/fixed, verify/fixed, top1/fixed, top4/fixed, top4/learned, top4/heuristic, top4/limited (2 repair + 7 graph steps). 21 configurations; 5,376 records/replica. No all-state score cache in the mixed pipeline. Initial cost shared across policies; report separately measures initial, repair and route phases and sums them as estimated pipeline cost. Repair and graph budgets are separate, not a universal FLOP cap. Track verifier scores, HLR repair calls, graph steps, order agreement, wrong and abstained outputs, wrong-to-right paths and regression. Initial typed calls equal operation count for each question. Full budgets: 15 repair steps, 15 graph steps (the typed program has at most 6 operations).

Total 47,680 prediction records across the two replicas (repeated configurations and orders are not independent samples).

## Fixed acceptance gates (per replica)

- >=99% on each retention category (typed, old clean/stress, fixed and learned full-budget graphs).
- No wrong output in low-budget learned retention at 3 and 7 steps.
- >=99% in every R8 recovery condition at rollback Top-4/full budget; zero initially correct final responses lost.
- >=95% joint correctness in each mixed family and corruption condition for primary policy repair4_learned; no invalid completed trace accepted.
- Zero wrong joint outputs at limited mixed budget (abstention is allowed, and coverage is reported).

No model selection on the exam. A FAIL identifies a bottleneck rather than triggering training or threshold adjustment. 100% is aspirational. No claim of general intelligence, learned BFS, autonomously learned rollback/routing, natural language understanding, or retention of original autoregressive L0–L2. New mixed typed composition is structured and explicitly programmed; the number and types of operations are provided. No broader language/generalization is established. Width 2048 deliberately deferred.

## Commands (PowerShell, single physical lines)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus009.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus009.py -v
& $py .\nexus009.py --device cuda --run .\runs\NEXUS-009
& $py .\nexus009.py --device cuda --run .\runs\NEXUS-009 --resume
```

All four checkpoints must be available under `runs`; optional `--checkpoints` sets a different root. Checkpoint hashes verified before and after the exam. `--audit-only` uses untrained weights, tests the interface only. `--small` uses random reduced models; results are not cognitive validation. Resume is at suite boundaries with manifest and prediction hashes. The output ZIP includes per-case JSONL, per-suite summaries, fixed verdicts, manifest and source snapshots. No original checkpoints copied or overwritten.
