# Validation NEXUS-009 (v0.9.0)

Executed CPU checks in PyTorch 2.10.0+cpu:
- 008 source manifest: 42/42 exact hashes. 007 replay hash consistent with 008 manifest. Checkpoint hashes pinned from reports (checkpoint bytes unavailable locally).
- Historical reconstruction: 24,386 hashes; both full-size exam datasets generated, 2,944 question presentations each; 480 additional graph/slice hashes per replica, no exact hash reuse.
- CPU audit width 1024/rank 128: PASS; random weights, finite outputs and four-module interface. Parameters: core 18,335,776; head 193,201; controller 3,123; verifier 27,761; total 18,559,861 (including inactive head branches).
- `python -m unittest discover -s tests -p test_nexus009.py -v`: 7/7 PASS (3.248s final). Graph/history separation, teacher and order pairing, label-free public boundary, committed-error propagation, Top-4 rollback and budgets, graph stage consumes repaired endpoint, immutable frozen models.
- Full reduced end-to-end CPU run (random width 64, one replica, groups/old-groups/recovery-groups=1): PASS technical, 1,352 retention + 3,264 recovery + 672 mixed = 5,288 prediction records. Random model did not pass cognitive gates, as expected. Resume produced the report again with identical prediction files validated by SHA256.
- Full previous regression suite attempted, interrupted by execution limit during test_nexus005r; no full-regression PASS claimed.
- Trained-checkpoint CUDA cognitive run NOT EXECUTED here. The real model resides on the user's machine. No performance guarantee.
