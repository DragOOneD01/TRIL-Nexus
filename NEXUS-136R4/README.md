# NEXUS-136R4 owner run guide

Revision fixing the NEXUS-136R3 pooling shape error:

```text
RuntimeError: Expected target size [8, 4], got [8]
```

Cause: 2-D attention `@` 3-D batched state in `_pool`; fixed with explicit
`(attention.unsqueeze(-1) * state).sum(dim=1)`.

Failed runs preserved:
- NEXUS-136R1/R2/R3 runs under their `runs/` folders.

Reuses NEXUS-136R1 fixed corpus and NEXUS-136 model/train/exam/lessons
read-only; same 4 arms, 2048-update budget and protocol.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R4\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R4\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name such as
`concept-acquisition-v2`.  `promotion` remains `NONE`.
