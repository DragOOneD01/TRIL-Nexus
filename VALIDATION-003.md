# NEXUS-003 validation

CPU, PyTorch 2.10.0+cpu. No CUDA device in validation container; GTX 1060 full school run remains untested.

- 22/22 unittest tests passed (14 unchanged + 8 growth tests), 24.930 s.
- Frozen packed factors produce identical forward results and input gradients matching the FP32-sign reference within tolerance; saved tensor hook confirms no full unpacked frozen factors retained for backward.
- Four mechanical growth/consolidation cycles, exact logits immediately before/after both operations, no changes to any old state during subsequent training, new factor gradients nonzero after gate starts moving.
- Causality, curriculum separation, replay schedule, exact resume including AdamW/RNG/current tensors and counters, and real short-run rejection tested.
- Two-stage end-to-end integration/resume test deliberately overrides acceptance to test the mechanism independently of learning; it is not evidence of mastery. Short real run with impossible threshold correctly rejected G0. No meaningful school competence claimed from CPU smoke tests.
- Small CLI audit passed.
- Full-width 1024, 8 blocks, rank 128 increments: 2 actual CPU AdamW updates per generation across G0–G3, all finite; exact logits after consolidation and subsequent growth on test inputs. This test bypasses curriculum acceptance to exercise all four mechanical stages; it does not demonstrate retention after extended learning.

Measured tensor counts from full-width test (MiB = bytes/1048576; not measured VRAM):

| Stage | Trainable parameters | Active resident tensor bytes | Frozen after consolidation bytes | Packed factor bytes after consolidation |
|---|---:|---:|---:|---:|
| G0 | 18,335,776 | 73,343,104 | 8,331,392 | 2,097,152 |
| G1 | 16,912,416 | 75,981,056 | 10,969,344 | 4,194,304 |
| G2 | 16,912,416 | 78,619,008 | 13,607,296 | 6,291,456 |
| G3 | 16,912,416 | 81,256,960 | 16,245,248 | 8,388,608 |

Trainable gradient + AdamW two moments estimate (excludes parameters themselves): 220,029,312 bytes in G0; 202,948,992 bytes in G1–G3. Runtime allocations include activation storage and temporary unpacked FP32 factors; only the real CUDA run will measure the peak. No performance guarantee for GTX 1060.
