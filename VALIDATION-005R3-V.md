# Validation NEXUS-005R3-V

- Four new CPU unit tests passed: split and graph integrity, no gold input / exact clean path parity, intervention behavior, batch-independent injection and paired metric accounting.
- CPU audit with actual full model width 1024, 18,335,776 parameters, all five evaluation conditions, graphs of sizes 2 and 8: PASS. Not a trained model.
- Reduced width 64 CLI integration: one seed, 2 updates per arm, stopped after step 1 then resumed; paired Segmented and HLR completed, standard and stress evaluations all conditions, report ZIP generated. No learning claim from this run. Refinement gate not reached in smoke test, original CUDA checkpoint files not available in container.
- No CUDA or full-scale replication tested here. R3 training loop reused unchanged.
