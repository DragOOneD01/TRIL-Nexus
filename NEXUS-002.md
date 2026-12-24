# NEXUS-002 — Factorization foundation (v0.2.0 experimental extension)

Install by extracting over the existing `TRIL-Nexus` directory; all original NEXUS-001 files are byte-identical. Do not delete `runs/` or `.venv/`. Old checkpoint source hashes remain valid. No imported weights, no upstream LittleBit code. Reference: Lee and Kim, LittleBit-2, arXiv:2603.00042 (ICML 2026).

## Run (Windows PowerShell)

Use the existing PyTorch-enabled Python environment; if the Nexus `.venv` is not equipped with torch, use the known working Geometric-Reasoning interpreter. No new Python dependencies. Commands assume working directory `F:\Project Wall-E\components\TRIL-Nexus`.

```powershell
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus002.py --device cuda --audit-only
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" -m unittest discover -s tests -v
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus002.py --device cuda --run .\runs\NEXUS-002
& "F:\Project Wall-E\components\Geometric-Reasoning\.venv\Scripts\python.exe" .\nexus002.py --resume --run .\runs\NEXUS-002
```

The last command is only for resuming. Saved suite settings override default CLI settings during resume. The working environment, source hashes and dataset must match. A partially completed gate is repeated. If interrupted before the first checkpoint of an arm, remove only that incomplete arm directory (not the whole suite) then resume. The suite creates all four arms sequentially; no exam is consulted until all training is complete. If an exam is interrupted, resume repeats the exams. Default training: 512 updates, batch 8, AdamW LR 3e-4, seed 42, gate 64. Use `--run` with a different unused directory for a fresh run. `--small` is for testing only, not the benchmark. Allow at least 15 GB free disk: all nine full training checkpoints per arm are retained; packed files are additional.

Send back `runs/NEXUS-002_report_<timestamp>.zip`. Contains individual predictions, training histories, manifests, code, packed-export verification and rotation diagnostic. Full checkpoints and packed models stay local, under each arm directory. Do not upload `.pt` files unless explicitly needed. For binary arms `final_packed.pt` is an inference-only format, not a resume checkpoint; `step_*.pt` are full FP32 master/AdamW/RNG states. Load packed file via `restore_packed(load(path))` in Python; implementation unpacks to FP32 factors for computation. No bitwise GPU kernels or claim of 1-bit VRAM usage.

## Experimental arms

| Arm | Width | Blocks | Rank | Trainable parameters | Packed payload (bytes) |
|---|---:|---:|---:|---:|---:|
| control | 512 | 8 | — | 25,877,504 | 103,510,016 (dense) |
| factorized | 512 | 8 | 128 | 9,169,920 | 36,679,680 (FP32) |
| binary | 512 | 8 | 128 | 9,169,920 | 4,173,824 |
| expanded_binary | 1024 | 8 | 256 | 35,117,056 | 10,444,800 |

Payload numbers include all parameter tensors, not file headers; actual file bytes measured in report. Expanded dense equivalent: 102,086,656 parameters. All use the original byte vocabulary, embeddings, learned positions, normalizations, attention causal mask and training dataset. The four linear matrices per block (fused QKV, attention output, FF up, FF down) are factorized. FP32 and binary equal-width arms begin from identical latent factor/scales and other model weights. Dense control starts with the exact original dense initialization and sampler. Each arm uses the same exposure order; parameter budgets and effective rank differ, so this is not a matched-compute or matched-parameter test. Fixed optimizer settings are deliberate; scale gradients can be large and are clipped with the original global norm limit. Results may require later LR tuning per arm. Historical exams are reused for comparison, not fresh independent evidence of general reasoning.

Forward: `y = row * A @ (latent * B @ (col * x)) + bias` in column-vector notation. A/B are FP32 for the factor arm; binary uses hard +/-1 forward and tanh surrogate backward. Learned row, column and rank scales remain FP32. We use Gaussian master-factor initialization, not the paper's pretrained SVD/Dual-SVID initialization. The separate post-training diagnostic on block 0 of the dense control compares balanced truncated SVD and shared orthogonal rotation (joint Procrustes) before binarization, with fitted latent scales. This is a reduced Joint-ITQ-inspired diagnostic, not full LittleBit-2, no residual compensation or distillation. It does not initialize the four training arms. Product invariance and decreasing alignment objective do not guarantee lower binary reconstruction error; both errors are reported.

Success criteria: binary vs FP32 factor comparison, expanded binary vs smaller binary, generalization per exam split and per position pair; inspect final and validation-best independently, together with actual GPU peaks and wall time. Compare dense arm to NEXUS-001. A model file compression ratio does not imply similar learning capacity or lower runtime RAM. No evidence yet of large-model training capability or of eliminating catastrophic forgetting.
