# NEXUS-152B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network/GSM8K access executed by
coding agent.

## Files

- `evidence152b.py` — fresh independent evidence-annotated math curriculum
  (8 general families, 64 eval cases fresh seed, public evidence graphs with
  quantities/roles/relations/goal/distractors), contrast candidate generator
  (structurally valid/executable but wrong answer; checks via 151 slot
  verifier/executor), gap probes (missing quantity/conflict/missing relation/
  missing goal), selfcheck.
- `grounding152b.py` — semantic justification proof checker: J1 quantity
  grounding, J2 operation support, J3 role/entity binding (relation args),
  J4 goal correspondence, J5 distractor handling, J6 conflict/insufficient
  evidence active gap, J7 structural/execution necessary only, J8 traceability
  record hash; executes only JUSTIFIED + native agreement; never reads gold.
- `run.py` — owner runner: selfchecks, prior nlsynth hash disjointness,
  eval/gold and gap/gold separated files, contrast component evaluation,
  gap evaluation, optional frozen 151 proposal arm filtered by justification,
  historical core/access/native retention gates, lineage hash checks, report/
  archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails / limits

No GSM8K data accessed; exposed 50 diagnostic unused; official test untouched;
no external LLM/internet/hidden solver; no training/weight/threshold/core
changes; public structured evidence graphs are supplied in this component
pilot; raw-language evidence extraction is explicitly NOT implemented yet and
must be a separate next bounded step on fresh unobserved language tasks;
`promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152B\run.py --device cuda --out .\NEXUS-152B\runs\grounding-v1
```
