# Validation NEXUS-006

- 9/9 new unit tests passed (CPU, including active-row compaction count, fixed baseline parity, short-budget abstention, target construction, graph split, permutation and exclusion of labels).
- Width 1024 CPU audit passed with randomly initialized core/head; fixed policy predictions match R7.
- Default datasets generated and verified disjoint from one another and historical graphs: 21,298 historical; 3,840/1,920/3,840 questions and 768/192/384 unique graphs. Exam contains 98 distance-15 cases.
- CPU reduced end-to-end run (random small backbone/head, 16 updates, 160 exam questions) and completed-run resume passed; all 9 policies produced reports. This is plumbing validation, not cognitive evidence. The random backbone naturally yields poor scores.
- Full inherited regression suite attempted but did not complete within execution limit; no full-suite pass claimed.
- CUDA and trained checkpoint evaluation NOT performed here. No GPU or actual checkpoint weights present.
