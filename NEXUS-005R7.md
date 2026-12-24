# NEXUS-005R7 v0.5.8 — Neural Algorithmic Reasoning: Parallel Frontier

Research experiment inspired by algorithmic supervision, not a reproduction of CLRS. Reuses the frozen first two HLR blocks from R6 Soft Corrupt. Exact SHA256 and configuration checked against the uploaded R6 manifest. Previous files and weights are not modified. The new head is saved separately; it requires the original checkpoint at deployment. Only the encoder portion of HLR is executed in this experiment, not the R6 recurrent decoder.

## Task
Given a directed graph, start and goal, predict shortest unweighted distance, or unreachable. No requested hop count is supplied. Train on graphs of 6/8 vertices, exam on 6/8/12/16 vertices, with separate maze and shortcut-rich families, dead-end branch, cycles and disconnected components. Forced start/end queries, disconnected queries, reverse and random queries; dev/exam also reverse edge order. Maximum explicit recurrence budget is 7 in training and 15 at evaluation, which is sufficient for a simple shortest path over 16 symbols. Twelve-hop forced maze paths are held out. The supplied graph is explicitly segmented and every graph is partitioned by canonical edge hash, including verified exclusions from previous experiments. Default 4096 training questions, 768 dev, 1536 exam (192 distinct exam graphs). Queries from the same graph are correlated.

## Arms
- `direct`: learned attention pooling over frozen edge embeddings, then predicts distance class directly.
- `frontier_final`: learned source/destination decoding per edge slot, max-product adjacency aggregation, recurrent parallel reachability propagation, final distance supervision.
- `frontier_deep`: same frontier mechanism plus auxiliary endpoint and per-step reachability supervision. Both auxiliary terms have weight 1.0.
- Matched greedy inference ablation for both frontier heads: follow the highest-scoring outgoing transition, without revisiting alternatives, stop below 0.5 confidence. Not a separate trained model.

Each head has 193201 allocated parameters at width 1024; different subsets are active (direct vs frontier). Same initial tensors and sampled training stream. Frozen HLR embeddings cached on CPU (cache time/memory reported separately). Recurrent propagation is fixed, differentiable max-product with monotonic retention; first-arrival probability from the increments in reachability, last class means unreachable. It does NOT learn the BFS update rule itself. True adjacency is never supplied to model inference. Python BFS constructs labels and test references only. The oracle adjacency unit test establishes correctness of the fixed propagation operator under ideal edge probabilities, not cognitive model performance. Edge roles are supervised only in `frontier_deep`. No goal labels used in selection except Dev; selection maximizes the minimum exact-distance accuracy across reachable/unreachable, then total exact-distance accuracy.

Default: 1024 updates per head, batch 16 balanced reachable/unreachable, AdamW lr 0.001, eval every 128. Report exact shortest-distance and binary reachability accuracy, per-distance/per-size/per-family slices, greedy results, endpoint pair accuracy, time and memory, prediction rows, source hashes and shared-stream hashes. Not a learned halting mechanism, explicit path reconstruction, cycle detection task or autonomous error recovery. Graphs contain cycles but the task is reachability/distance. No natural language, weighted edges or unrestricted graph reasoning yet.

## Run (PowerShell)
```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005r7.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005r7.py -v
& $py .\nexus005r7.py --device cuda --run .\runs\NEXUS-005R7
& $py .\nexus005r7.py --device cuda --run .\runs\NEXUS-005R7 --resume
```
Resume at evaluation checkpoints; repeat flags. Audit uses random weights at full width unless `--small` is specified; not an audit of the actual trained checkpoint. Preserve `runs/NEXUS-005R6/soft_corrupt/selected.pt`. Report: `NEXUS-005R7_report_<timestamp>_<suffix>.zip`. Contains JSON/source snapshots, not trained weights.
