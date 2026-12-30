# NEXUS-136R3 owner run guide

Revision fixing the NEXUS-136R2 pointer shape error:

```text
RuntimeError: Expected target size [8, 4], got [8]
```

Cause: `query @ state.transpose(-1,-2)` left a singleton dimension so
`action_logits` was `[B,1,4]` instead of `[B,4]`.  NEXUS-136R3 fixes this with
explicit column-vector pooling/pointer queries.

Reuses NEXUS-136R1 fixed corpus and NEXUS-136 model/train/exam/lessons
read-only; same 4 arms, 2048-update budget and protocol.

Failed runs preserved:
- `NEXUS-136/runs/concept-acquisition-v1`
- `NEXUS-136R1/runs/concept-acquisition-v1`
- `NEXUS-136R2/runs/concept-acquisition-v1`

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R3\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R3\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name such as
`concept-acquisition-v2`.  `promotion` remains `NONE`.
