# NEXUS-149CR2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.**

## Bug fixed

149CR1 loaded old 149B modules: `curriculum149c.py` path insertion put
`NEXUS-149B` before `NEXUS-149BR1`. Old curriculum had duplicate hashes
(`curriculum_unique=False`), and old `math_runtime149b.evaluate` rejected
scalar literals, making some exact programs unexecutable (0/70 answer accuracy
despite 20 program_exact). R2 preloads fixed 149BR1 modules and local fixed
`curriculum149c.py`, asserts provenance, keeps CUBLAS env first; reuses
NEXUS-149C/149CR1 runner logic read-only. No other design/gate changes;
fresh run required; old runs preserved.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149CR2\run.py --device cuda --out .\NEXUS-149CR2\runs\train-v1
```
