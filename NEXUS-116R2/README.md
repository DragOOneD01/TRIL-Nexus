# NEXUS-116R2 owner run guide

Post-hoc evaluation-only audit of the frozen NEXUS-116R1 checkpoint (zero
updates):

- recomputes the original strict faithful metric (`frame mismatch <= 1`) without changing it;
- adds an independent authored schema oracle (test oracle only) and validates it with semantic contrast cases (`has/owns` accepted just as corpus alternants; `has/wants`, quantity, polarity, owner, item, relation, type/color changes rejected);
- writes `human-audit.json` / `human-audit.csv` with all 8 novel candidates, all 49 seen rows rejected by strict metric and the novel failure details;
- human labels stay `PENDING` — fill ACCEPT/REJECT and notes manually.

## Run

From `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-116R2\run.py --device cuda --beam 16 --source-fit-dir .\NEXUS-116R1\runs\composed-v1 --out .\NEXUS-116R2\runs\audit-v1
```

Status: **IMPLEMENTED_NOT_RUN**.
