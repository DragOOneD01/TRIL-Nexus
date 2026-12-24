# NEXUS-005R3 validation

CPU, PyTorch 2.10.0+cpu. No CUDA device here.

- 31/31 tests passed (25 prior + 6 new), 23.305 seconds.
- New tests: graph partition and gold consistency, no access to answer field in input packing, full-vocabulary logits and gradient availability in each arm, raw backbone parity, masking of padded slots, uniform-read ablation, permutation parity and finite random corruption path, exact resume of selected tensors/history, paired group metrics.
- Full-width audit: 1024 width, rank 128, 8 physical blocks; finite gradients for all five arms, each 18,335,776 parameters.
- Reduced CLI end-to-end: 2 updates per arm, 2 Dev and 2 Exam groups; all five report sections generated; exact matched training stream hashes; no errors; no mastery and conditional refinement correctly skipped.
- No sustained CPU school training or full CUDA experiment. Conditional refinement training end-to-end not triggered; corruption forward tested only. No cognitive success claimed.
- R2 report source graph exclusion hashes extracted from actual report (SHA256 recorded in nexus005r3_previous_graphs.json).
