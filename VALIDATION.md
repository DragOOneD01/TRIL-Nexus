# NEXUS-001 local validation

Environment: Python runtime with PyTorch 2.10.0+cpu. No CUDA device tested.

- 8/8 unit tests PASS: UTF-8 roundtrip, dataset partitions, answer-only loss, causal masking, right-padding invariance, tied weights, exact resume, strict generation scoring.
- Micro CPU forward audit PASS, 25,877,504 parameters.
- Micro CPU 4 AdamW updates PASS, finite gradients/weights; loss 5.8516178 → 2.8492672 on different sampled batches (not evidence of generalization).
- Smoke 16-update run: interrupted at 8 and resumed; final model, optimizer, RNG, counters and best-step selection exactly equal to uninterrupted run. Final exam and report ZIP generated. These are engineering checks, not a trained model.
- Preliminary smoke learning run (before adding training diagnostic panel): 256 updates, validation 0 → 29/112, no final exam run. No claim of mastery.
- Full Micro 512-update training, CUDA and actual user hardware: NOT TESTED.
