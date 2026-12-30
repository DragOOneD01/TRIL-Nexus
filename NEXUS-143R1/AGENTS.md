# NEXUS-143R1

Fix for NEXUS-143 probe worlds exceeding the native inventory VM limit. Root
TRIL-Nexus instructions apply; NEXUS-120..143 and all earlier artifacts/runs
remain read-only.

- R0 result: `zorb` attribute and `blims` action streams passed; `quill` item
  stream was `inconsistent` because each quill observation/query world had 6
  distinct inventory groups while native `quant086.plan_for` explicitly raises
  `Unresolved('The native inventory limit is four distinct groups and five
  events.')`. Every quill candidate therefore failed native execution.
- R1 provides fresh `probes143.py` with quill worlds reduced to 4 groups
  (`boxes`, `cups`, `apples`, `pears`); absent item candidates fail native
  execution and do not match. All stage/query expectations unchanged.
- Reuses NEXUS-143 `induce143.py` and `inventory143.py` read-only; failed
  NEXUS-143 run remains preserved.
- No training, no checkpoint modification, no external LLM, no internet.
- `promotion` remains `NONE`; human semantic audit remains pending.
- New outputs use fresh folders under `NEXUS-143R1/runs`.
