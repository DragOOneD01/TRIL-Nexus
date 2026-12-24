# NEXUS-004 validation

CPU, PyTorch 2.10.0+cpu. CUDA unavailable in validation environment. No full-width GPU validation or cognitive mastery claimed.

- 7/7 new unit tests passed: exact single-pass G0 parity; exact reset8 parity and different recurrent output; causality at all depths; checkpoint/non-checkpoint gradient parity including BPTT at depth 8; unchanged parameter identities/count; deterministic, nonoverlapping graph signatures and independently computed graph answers; paired recovery counts.
- Small CLI audit passed: all parameter gradients finite at depth 8.
- Reduced-evaluation integration: real small-model AdamW updates (4 matched steps per main arm, 15 one-pass nominal compute-control updates); planned interruption after 2 updates, resume, all final arm checkpoints, all depth evaluations, reset ablation, paired statistics and report archive completed. Dev and exam were limited to two prompts each only for this mechanical smoke test; no performance conclusions.
- Full school small-model smoke ran control and recurrent training through 4 steps, including planned pause/resume, with full 208-row dev evaluations. Container execution time limit interrupted held-out exam reporting; not counted as a completed full school run.
- Original source files verified byte-for-byte against the provided NEXUS-003 report. Original tests/docs were not part of that report; new tests do not replace existing tests on the user's machine.
- Full-width configuration retains the 18,335,776 trainable parameters of NEXUS-003 G0; recurrence adds none. Real VRAM, runtime, convergence, recovery, and performance at width 1024 remain unmeasured. NEXUS-004 does not yet test frozen growth, explicit error detection, adaptive stopping, or the 4-2-1 pyramid.
