# NEXUS-116R1 owner run guide

Prioritized faithful-realization experiment after NEXUS-115:

- base realizer learns to generate **positive** surface from semantics with polarity normalized to `@positive`;
- a learned **polarity edit** maps positive surface + `@polarity @negative` to negative surface;
- at realization time for a negative semantic target, base realization runs first, then the polarity edit;
- held-out `there_in` negative can therefore compose seen positive `there are X in the Y` with the learned negation edit instead of requiring the absent template target in study;
- parser replay protects the NEXUS-115 parser; a frozen NEXUS-115 anchor is reference;
- fresh dev/exam surfaces exclude NEXUS-115 and attempted NEXUS-116 prepared splits.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R1\run.py --mode all --device cuda --source-fit-dir .\NEXUS-115\runs\predicate-v1 --updates 256 --beam 16 --seed 116131 --out .\NEXUS-116R1\runs\composed-v1
```

If the output folder exists, use a fresh name such as `composed-v2`.

Status: **IMPLEMENTED_NOT_RUN**.
