# Validation NEXUS-008 v0.8.0

Environment: Python / PyTorch 2.10.0+cpu. No CUDA / trained 007 checkpoint in this environment.

- Source reference generated from NEXUS-007_report_20261215_165135_606567800.zip, replay/outcome.json and manifest.json. The outcome records strict retention and selected SHA256. Historical dataset reconstruction and source equality verified in end-to-end smoke (23,858 historical hashes).
- 9/9 new unit tests PASS: actual committed symbol feedback, localization and suffix repair, budget and abstention, clean path retention, Top-K recovery, public input only, dataset validity/separation, calibration, neural cache parity/frozen core.
- Complete regression discover `test_nexus*.py`: 88/88 PASS (30.312s).
- Full-width random CPU audit PASS: 18,335,776 core and 27,761 verifier params; parity to one-hop HLR on restricted candidate vocabulary.
- Small end-to-end smoke PASS: `--small --device cpu --steps 2 --eval-every 1 --batch 8 --eval-batch 32 --train-groups 1 --dev-groups 1 --groups 1`; 12 train, 24 Dev and 64 Exam tasks, all 81 combinations. Produced JSONL and zip report. Random core and two verifier updates are not evidence of cognitive performance.
- Resume completed run PASS, checks manifest/checkpoint and per-case prediction hashes; mid-training interruption not tested.
- Full trained CUDA experiment NOT RUN. Logical policy costs are not actual GPU execution speed measurements.
