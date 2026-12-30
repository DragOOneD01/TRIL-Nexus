# NEXUS-149CR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.**

## Error fixed

NEXUS-149C failed at `release.run_architecture` with PyTorch deterministic
CuBLAS RuntimeError after training. `CUBLAS_WORKSPACE_CONFIG` was set only
inside NEXUS-146/run.py loaded at the end, after torch/CUDA init. R1 sets
`CUBLAS_WORKSPACE_CONFIG=:4096:8` before importing torch/loading the runner.

## Files

- `run.py` shim (env fix, version `NEXUS-149CR1`, fresh output path).
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.
- All model/curriculum/gates reused read-only from NEXUS-149C; old failed run
  preserved.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR1\run.py --device cuda --out .\NEXUS-149CR1\runs\train-v1
```
