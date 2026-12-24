# NEXUS-006 — Adaptive Neural Routing: Learned Halting (v0.6.0)

Goal: learn when to stop R7 max-product frontier propagation, while retaining accuracy. This is a first routing experiment, not yet a general compute scheduler. R6 HLR and R7 Frontier Deep are immutable; both checkpoint hashes are verified against the actual R7 report. The public maximum remains 15 iterations. No teacher graph traversal is used during inference.

## Protocol

- Fixed: original R7 distribution at a fixed budget (3, 7, 15). At a short budget, the remaining mass means abstain, not proven absence.
- Heuristic: threshold on current goal score and change in the frontier. Both thresholds calibrated on Dev.
- Learned: MLP 12→48→48→3 (3,123 parameters), trained on frozen predicted frontier summaries. Actions CONTINUE / FOUND / ABSENT. Uses current and previous state, arrival mass, state change and aggregate statistics, not node identities or future states. Supervised labels are based on reference distances and reachable-component depth; teacher is training/evaluation only. Two action thresholds calibrated on Dev by minimizing errors first and total executed steps second. At the full cap, undecided cases fall back to R7's distribution. At short caps, undecided cases abstain. A predicted ABSENT is not a formal proof.
- Adaptive execution compacts active rows and actually skips propagation on stopped rows. Report counts executed row-iterations, controller evaluations, wall time, CUDA reserved/allocated memory, wrong answers, false unreachable, false reachable, abstentions, and per-example predictions. Timing excludes encoding and includes adaptive overhead; fewer iterations need not mean lower latency.
- 3,840 train questions (768 graphs), 1,920 Dev (192 graphs), 3,840 Exam (384 graphs), 21,298 historical graphs excluded. Train/Dev 6–8 nodes, exam 6–16; max training distance 7, exam 15, with 98 distance-15 questions. Maze, random, chain, cycle families. Two edge orders in Dev/Exam. Training 1,024 updates, batch 128, LR .001, seed 80627. No exam used for threshold selection.

## Run (PowerShell, from TRIL-Nexus)

```powershell
$py = 'F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe'
& $py .\nexus006.py --device cuda --audit-only
& $py -m unittest discover -s tests -p test_nexus006.py -v
& $py .\nexus006.py --device cuda --run .\runs\NEXUS-006
& $py .\nexus006.py --device cuda --run .\runs\NEXUS-006 --resume
```

Required: `runs/NEXUS-005R6/soft_corrupt/selected.pt`, `runs/NEXUS-005R7/frontier_deep/selected.pt`. No original checkpoint is overwritten. New `controller.pt`, `resume.pt`, manifest, calibration and per-condition JSON are saved in the run directory. Report `NEXUS-006_report_*.zip` includes source hashes, sources and results but no model weights.

## Acceptance

Compare full-budget learned and heuristic policies against fixed_15 on identical unseen graphs, separately on ID/OOD, reachable/unreachable, and distance 15. Prefer no loss of correct answers or increase in false unreachable, and measurable savings in row-iterations and actual wall time. Compare learned directly against heuristic; if heuristic wins, do not claim a learned routing advantage. Short budgets must distinguish abstention from a wrong answer. One seed, synthetic relations, frozen transition module and fixed recurrence limit generalization. No cross-module routing or autonomous recovery after a wrong committed decision yet.
