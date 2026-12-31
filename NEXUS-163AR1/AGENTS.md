# NEXUS-163AR1

Fix release for NEXUS-163A CUDA deterministic CuBLAS crash. Root TRIL-Nexus
instructions apply; NEXUS-163A and all earlier versions/runs/checkpoints
read-only.

- 163A crashed before the comparison/error-analysis outputs in native access
  regression gate: `RuntimeError: Deterministic behavior ... CuBLAS ... set
  CUBLAS_WORKSPACE_CONFIG=:4096:8` because env var was not set before
  torch/CUDA initialization. R1 sets `os.environ.setdefault(
  'CUBLAS_WORKSPACE_CONFIG', ':4096:8')` at module top before imports; updates
  version/folder guard to NEXUS-163AR1; fresh output folder required.
- Same diagnostic logic: structured evidence spec arm vs raw-language frozen
  162A arm on same real salt=NEXUS-158A dev/sealed rows; 162A error
  decomposition (op/left/right/swapped/accepted vs abstained); HRL 8-contract
  catalog audit; exposed-50/SVAMP regression; no training/GSM8K/external LLM;
  `promotion = NONE`. New outputs under `NEXUS-163AR1/runs`.
