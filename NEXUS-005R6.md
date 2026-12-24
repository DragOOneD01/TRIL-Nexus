# NEXUS-005R6 v0.5.7 — Compositional Latent Reasoning

Research experiment inspired by intermediate supervision and shared-weight recurrence, not a reproduction of LOTUS or TRM. Start from the immutable R4 `runs/NEXUS-005R4/full_replay/selected.pt`, checked against the exact SHA256 from the R5 manifest. No changes to previous files or checkpoints.

## Task
Given a graph of unique incoming/outgoing relations, a starting symbol, direction and requested hop count, return the final symbol. Primary path may continue beyond the target; a separate distractor path competes for attention. Both directions and reversed edge ordering are evaluated. Train on hops 1–3, exam includes hops 4–6 and up to 12 edges. Graphs are partitioned by canonical hash; historical R5 train/dev/exam regenerated and excluded. One-hop replay uses one of six examples at the default batch size (16.7%; not 25%). One-hop retention is measured on new graphs, not all past tasks. Training pool: 6144 examples; dev: 384; exam: 768 at default settings. Graphs and their reversed presentations are correlated; do not interpret questions as independent observations.

## Arms
- frozen_hard: existing HLR, greedy token feedback, no training.
- frozen_soft: existing HLR, expected token embedding feedback, no training.
- direct: trained one-pass HLR with hop count token, final supervision.
- hard_deep: trained shared-weight recurrence, discrete greedy feedback and intermediate supervision.
- soft_final: differentiable recurrence, final supervision only.
- soft_deep: differentiable recurrence with intermediate supervision (0.5 auxiliary loss weight).
- soft_corrupt: same as soft_deep plus random coarse-read replacement with probability 0.25 per hop.

Encode relation slots once, then reuse HLR per hop. Continuous feedback is an expected embedding over the 260-token distribution, not arbitrary hidden-state thought. Hard feedback uses greedy argmax without teacher forcing. No target label, matching relation or symbolic graph traversal enters inference. A fixed public hop count controls recurrence. Direct receives a count token for hops >1; all arms use identical parameter count and initial weights. Same training stream for all trainable arms; 1024 updates, batch 6, AdamW lr 3e-4; selection on dev prioritizes one-hop retention >=95%, then worst of 2-hop and 3-hop accuracy. If no eligible checkpoint exists, do not claim retention success. No selection using exam.

Stress test replaces coarse read at every hop with randomly selected valid slot, independently of labels (may be correct by chance). Does not corrupt the recurrent node itself and does not demonstrate autonomous error detection. Final answer accuracy, complete path accuracy, per-hop-depth and direction, graph size, clean/stress transitions, time and memory are reported. Compare hard vs soft, final vs intermediate supervision, clean vs corrupt, and frozen vs educated models. Additional recurrence costs must be considered against direct. Multi-trajectory search is intentionally held out to avoid confounding.

## Run (PowerShell)
```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus005r6.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus005r6.py -v
& $py .\nexus005r6.py --device cuda --run .\runs\NEXUS-005R6
& $py .\nexus005r6.py --device cuda --run .\runs\NEXUS-005R6 --resume
```
Resume at evaluation checkpoints; repeat original flags. Preserve the `runs` tree. Report is `NEXUS-005R6_report_<timestamp>_<suffix>.zip`. Contains JSON predictions, history, manifest, source snapshots; trained weights remain locally in `runs`.
