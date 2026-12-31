# NEXUS-166A-3R1

Fresh fix version for NEXUS-166A-3. Root TRIL-Nexus instructions apply; all
earlier versions/runs/checkpoints are read-only; NEXUS-166A-3 and its failed
run remain preserved unchanged.

- Root cause of 166A-3 `PARTIAL_OR_FAILED`: the five shared counterfactual
  probes (`c-owner-bella`, `c-owner-nora`, `c-attr-red`, `c-item-boxes`,
  `c-mixed-virel-boxes`) used a world with 5 distinct inventory groups.  The
  frozen native VM (`quant086.plan_for`) hard-limit is 4 distinct groups
  (`len(groups) > 4` -> `Unresolved`), so native execution failed even though
  model objective parsing was exact.  That cascaded to query checks, prior
  baseline old failures, ablation retained failures and cold reload.
- R1 imports NEXUS-166A-3 probes read-only and replaces only that shared
  counterfactual world with 4 groups: bella cups blue 7, nora cups blue 3,
  bella cups red 4, bella boxes red 9.  Expected objectives/answers unchanged.
- R1 imports the delivered NEXUS-166A-3 runner read-only via importlib and
  overrides only `HERE`, `VERSION='NEXUS-166A-3R1'`, `build_query_probes` and
  `IMPORTED_ASSETS`; no earlier file is edited.
- No training/weights/LLM/internet/third-party or benchmark data; owner runs
  locally.  Fresh outputs under `NEXUS-166A-3R1/runs`; `promotion=NONE`.
