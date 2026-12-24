# Technical validation — NEXUS-007

- CPU audit at width 1024, rank 128: 18,335,776 core parameters, 5,569,544 protected parameters, finite logits, no gradients on protected parameters.
- 7/7 new unit tests passed (typed graph validity, public inputs/label independence, protected encoder parity after update, masked KD, per-case retention, deterministic replay, cross-domain split isolation).
- Focused regression: R6 8/8, R7 7/7, 006 9/9, 007 7/7 (31/31 total).
- Rebuilt 22,642 historical graph identities from prior manifests. Default train 2,304 typed + 1,536 replay tasks; dev 288 typed + 960 old + 320 graph queries; exam 736 typed + 1,056 old + 640 graph queries. Graph evaluation repeats each query across four policies/budgets; old tasks run clean and perturbed. Exam has 20 typed, 76 old, 64 graph graphs.
- End-to-end CPU smoke with random width-64 models, 2 updates per trained arm, all four arms + baseline, generated report; completed-run resume also generated report. Selected checkpoints in smoke remained step 0 (not a cognitive test). Resume of an interrupted training run was not tested independently here.
- Real learned checkpoints and CUDA not available in the creation environment; no cognitive acceptance result. Full prior regression not rerun. No claim of acceleration, EWC, or exact retention beyond measured test cases.
