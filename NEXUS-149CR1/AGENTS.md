# NEXUS-149CR1

Fix for NEXUS-149C RuntimeError at `release.run_architecture` after training:
deterministic CuBLAS complained because `CUBLAS_WORKSPACE_CONFIG` was not set
before torch/CUDA initialization. Root instructions apply; NEXUS-149C and all
earlier artifacts/runs read-only.

- R1 sets `CUBLAS_WORKSPACE_CONFIG=:4096:8` before importing torch/loading the
  149C runner; reuses NEXUS-149C modules read-only; fresh output folder.
- No training/curriculum/model/gate logic changes; same no-benchmark-fitting
  guards, no GSM8K training, test untouched; promotion NONE.
- New outputs under `NEXUS-149CR1/runs`.
