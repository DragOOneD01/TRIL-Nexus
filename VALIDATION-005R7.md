# Validation — R7 v0.5.8
- Seven new unit tests passed on CPU (PyTorch 2.10.0+cpu): graph splits/long distances, exact operator against BFS with oracle adjacency, greedy dead end, label rejection, distribution/permutation invariance, gradient/frozen core, padding.
- Full-width CPU audit: 18,335,776 frozen core parameters; 193,201 head parameters; finite normalized distributions (all eight sums 1.0). Random initialization, not the trained checkpoint.
- Reduced width64 CPU run completed all three arms (4 updates, batch 4, train groups 2, eval groups 1); report generated. Completed-run resume regenerated report successfully with identical manifest and stored selected hashes. Mid-training interruption/resume not specifically tested.
- Historical source/dataset hash verification completed during both reduced runs.
- Full prior regression suite started but interrupted by environment time limit; no full-suite pass claimed. Original R6 package files byte-identical.
- Full CUDA experiment and actual R6 trained checkpoint unavailable locally; no cognitive acceptance claim. Smoke results not evidence of learned competence.
