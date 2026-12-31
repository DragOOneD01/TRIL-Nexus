# NEXUS-163AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Bug fixed

NEXUS-163A crashed in native access regression gate with CUDA deterministic
CuBLAS error (`RuntimeError: Deterministic behavior was enabled ... uses CuBLAS
... set CUBLAS_WORKSPACE_CONFIG=:4096:8`). Cause: env var was not set before
torch/CUDA initialization. R1 copies 163A files into NEXUS-163AR1, sets
`os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')` at module top
before any torch import, updates version/folder guard to NEXUS-163AR1 and
requires fresh output folder. Diagnostic logic unchanged; failed 163A run
preserved.

## Logic

Structured evidence spec arm (curriculum -> evidence157a -> synthesis157a strict
gap guard -> 152B J1-J8 -> native 151/VM) vs raw-language frozen 162A arm on
same salt=NEXUS-158A dev/sealed rows; 162A error decomposition
(op/left/right/swapped/accepted vs abstained); HRL 8-contract catalog audit;
exposed-50/SVAMP observed regression; historical gates; no training/GSM8K/LLM;
`promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-163AR1\diagnostic163a.py --device cuda --license-ack --out .\NEXUS-163AR1\runs\grounding-diag-v1
```
