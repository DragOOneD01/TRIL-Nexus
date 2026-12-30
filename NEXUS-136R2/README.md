# NEXUS-136R2 owner run guide

Revision fixing the first-batch tensor-shape error from NEXUS-136R1:

```text
RuntimeError: Tensors must have same number of dimensions: got 3 and 2
```

Cause: owner/quantity pointer queries used an extra `[None]` dimension.  Fixed
in NEXUS-136R2 `model136.py`; corpus fix from NEXUS-136R1 is reused read-only;
same 4 arms, 2048-update budget and protocol.

Failed runs remain preserved:
- `NEXUS-136/runs/concept-acquisition-v1`
- `NEXUS-136R1/runs/concept-acquisition-v1`

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R2\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R2\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name such as
`concept-acquisition-v2`.  `promotion` remains `NONE`.
