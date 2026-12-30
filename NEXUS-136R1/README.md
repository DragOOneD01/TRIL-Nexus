# NEXUS-136R1 owner run guide

Revision fixing the NEXUS-136 corpus preparation crash:

```text
KeyError: 'attr:red'
```

Cause: `corpus136.STUDY_PAIRS` used concept IDs (`attr:red`, ...) instead of
attribute surfaces (`red`, ...).  NEXUS-136R1 fixes that lookup and reuses
NEXUS-136 `lessons136.py`, `model136.py`, `train136.py`, `exam136.py`
read-only.  Same 4 arms, same 2048-update budget, same protocol.

The failed NEXUS-136 run remains at
`NEXUS-136/runs/concept-acquisition-v1`.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-136R1\run.py --mode all --device cuda --updates 2048 --seed 136031 --out .\NEXUS-136R1\runs\concept-acquisition-v1
```

If the output folder exists, use a fresh name such as
`concept-acquisition-v2`.  `promotion` remains `NONE`.
