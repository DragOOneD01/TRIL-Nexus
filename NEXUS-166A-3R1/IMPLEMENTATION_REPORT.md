# NEXUS-166A-3R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No experiment/inference executed by coding agent.

## Root cause from 166A-3 run

All architecture/integrity/retention/HRL/checkpoint/explanation/conflict
gates in NEXUS-166A-3 were True (`gates` show only query/baseline/ablation/
cold-reload failures).  The 5 failed probes all used the shared counterfactual
world with 5 distinct inventory groups.  The frozen native VM
(`NEXUS-086R1/quant086.plan_for`) rejects `len(groups) > 4`.  The model parsed
all 5 expected objectives exactly, but native execution returned not executed;
the same 5 probes then appeared as retained failures in ablations/prior
baseline/lesions and cold reload.

## R1 change

- `probes166a3r1.py`: imports NEXUS-166A-3 probe builders read-only; replaces
  only the shared counterfactual world with 4 groups while preserving all
  expected objectives/answers; checks the 5 probe IDs were updated.
- `run.py`: imports NEXUS-166A-3 runner read-only via importlib; overrides
  `HERE`, `VERSION`, `build_query_probes`, and `IMPORTED_ASSETS`; delegates to
  the same main.  No old file modified.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Same bounded formal-inventory 136R4 domain and limits as 166A-3; no
benchmark/LLM/training; `capability_result=PARTIAL`, `promotion=NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-3R1\run.py --device cuda --out .\NEXUS-166A-3R1\runs\grounding-generalization-r1-v1
```
