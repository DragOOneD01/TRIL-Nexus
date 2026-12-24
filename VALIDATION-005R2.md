# NEXUS-005R2 validation

CPU, PyTorch 2.10.0+cpu. CUDA/full cognitive run not tested.

- Full regression suite 25/25 PASS (20 existing + 5 new), 19.864 seconds in the validation environment.
- New tests cover semantic split and all four interventions, old assessed graph exclusion, deterministic stream, paired metrics and strict evidence/EOS scoring, ranking objective gradient signs, matched exposure counts, resume equality bit for bit, and failure gate behavior.
- Small CLI audit PASS. Full-width 1024 CPU audit PASS: 18,335,776 trainable parameters; one actual AdamW update per method from identical weights; finite CE and gradients. Target token counts 16 / 16 / 40 per batch for conventional / contrastive / explicit.
- Small real CLI run with two-update foundation budget rejected L0 and produced a report without intervention arms.
- Separate small integration smoke with artificially overridden foundation gate exercised all three interventions for two updates each, matched stream hash, identical foundation checkpoint hash and ZIP integrity. The promotion override was confined to the test process; no override exists in the shipped CLI. This is not evidence of mastery.
- Default L3 Dev/Exam group generation validated at 32/64 groups; 960 canonical/novel prompts all distinct; 192 distinct underlying exam graphs. Each group consists of six correlated questions, not six independent experimental units.
- Existing files checked byte-for-byte against 0.5.1 archive. No older files modified.

No claim of improvement or resolution of L3 before local CUDA results. The explicit arm consumes more target tokens and autoregressive decoding work; all arms use matched update/example budgets, not FLOPs. The new L3 examination excludes previously assessed graph hashes, but is a narrow A–P graph task and does not establish language generalization.
