# NEXUS-153CR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding
agent.

## Bug fixed

NEXUS-153C failed at line 256 before training with
`TypeError: argument should be a str object or an os.PathLike object...`
during `sealed_eval_hashes_sha256`: `_sha` expects a file path, a JSON string
encoded to bytes was passed. R1 adds `_sha_bytes(value)` and uses it there.
All other code/logic/protocols unchanged; failed `NEXUS-153C/runs/real-train-v1`
preserved.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153CR1\run.py --device cuda --license-ack --out .\NEXUS-153CR1\runs\real-train-v1
```
