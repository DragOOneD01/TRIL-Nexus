# NEXUS-005R4 validation

CPU, PyTorch 2.10.0+cpu. No CUDA hardware or original trained reference weights in this environment. Full cognitive experiment untested.

- 40/40 unittest tests passed (35 unchanged + 5 new), 24.541 s. New tests: binary mask cardinality and gradient isolation, unchanged base and disabled-mask exact logits, sparse mask restoration and validation, query roles, semantic graph separation, matched replay/no-replay shared rows, transition accounting, bitwise CPU resume (active scores and AdamW state).
- Width 1024 CPU audit passed: 18,335,776 base parameters, 5,242,880 mask scores, 26,208 deletions, 104,832 bytes of int32 indices; gradients finite/nonzero for all score tensors, no base gradient, exact disabled parity. Audit before final reporting-only adjustments.
- Small CLI run with all six arms, two updates per trainable arm, one group per size, paused and resumed, produced valid report. Final revision also resumed partial small run and completed all six arms; matched stream flags true and parity 0.0, unchanged base true for all frozen arms. Random small model scored zero; this is only integration validation, not a learning result.
- Historical provenance verified, 12,861 excluded graph hashes. Source and checkpoint validation on real CUDA reference remains local to user.
