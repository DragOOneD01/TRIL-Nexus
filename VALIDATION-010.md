# Validation NEXUS-010 v0.10.0

Executed using PyTorch 2.10.0+cpu in the build environment.
- Reopened actual NEXUS-009 report; both verdicts passed. Pinned exact 009 manifest; source hashes verified through `history()`. Historical reconstruction excluded 25,346 graph hashes, including 009. 
- Initial CPU-only memory pilot (seed 130101, 8192 active keys): 32/32 known retrieved for clean, partial, noisy; 0/32 severe, all abstained (nearest severe top1 2/32). Calibrated fuzzy lookup accepted one deleted and one never-stored complete key erroneously; no partial/noisy/severe wrong accepts in this pilot. 4,194,304 bytes FP32 index matrix. This finding motivated an additional hybrid policy, exact for authoritative complete keys. The initial pilot is NOT the final exam; final default seed changed to 130201. No thresholds tuned to final full-scale exams.
- Final code 8/8 new unit tests passed (0.517 s): versioning/persistence, exact current lookup, cue corruption/reproducibility, hybrid full-key rule, tie abstention, public payload/order, calibration and accounting, no substitution of the correct context after incorrect retrieval.
- Focused previous 008/009 regression: 16/16 passed (3.762 s).
- CPU audit width 1024/rank 128: PASS with random weights, including memory and frozen four-module interfaces.
- Final reduced end-to-end (`--small --replicas 1 --groups 1 --sizes 32 128`): technical PASS, 8,768 prediction records, all four memory gates passed; cognitive gates failed as expected with random weights. Resume verified prediction and journal hashes and produced report again.
- Full original regression not run in this turn. No actual trained checkpoints available in build environment; CUDA cognitive validation NOT executed here. No claim of semantic understanding, learned memory keys, long-term retention beyond journal, or acceleration over database lookup.
