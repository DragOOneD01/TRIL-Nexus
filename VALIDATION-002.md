# NEXUS-002 validation — local CPU

- 14/14 unittest tests passed (8 original + 6 new). Includes exact dense initialization parity, dense-equivalent factor forward, gradients for every factor/scale, hard-sign forward, causal mask, packing including non-byte-aligned lengths, exact unpacked logits, binary resume, rotation product preservation and monotonic alignment objective.
- 4/4 reduced-profile audits passed.
- Full suite reduced CPU, seed 42, 2 updates per arm, interrupted after control gate 1, resumed successfully through all four arms, all exams and report. Binary packed exports reproduced all final evaluation predictions. This is a functional integration test, not a meaningful accuracy benchmark.
- Full-sized profiles CPU: two batch-8 training updates each, all finite. Losses: dense 5.8516, 3.2882; factorized 5.3396, 3.7783; binary 5.4459, 3.7109; expanded binary 5.6451, 3.7083. Unclipped gradient norms are much larger in factored arms; training uses the original global clipping threshold 1.0, not a tuned optimizer.
- NEXUS-001 exam archive integrity verified, all original source hashes and dataset fingerprint matched the current original code exactly.
- Full 512-update benchmark, CUDA/Pascal performance and generalization NOT tested here. Joint rotation diagnostic is a simplified independently implemented experiment, not upstream LittleBit-2 replication. Packed checkpoint loads into FP32 computation buffers.
