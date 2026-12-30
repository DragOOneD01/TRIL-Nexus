# NEXUS-145B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload or evaluation was executed.

## Files in `NEXUS-145B`

- `probes145b.py` — common-format streams `vora`, `shen`, `frin`, `flarg`,
  `beside` without role fields + attribute/item/action query probes.
- `harness145b.py` — category hypothesis generation, retrieval per category,
  native verification with structural context checks, HRL contract-planned
  loop, HRL Frontier selection/reconciliation grouped by category, category
  journal make/save/load.
- `inventory145b.py` — Step A wrapper over NEXUS-145A.
- `run.py` — full category discovery loop + query checks + cold reload +
  integrity/native gates + taxonomy fields.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- Direct-frozen NEXUS-136R4 checkpoint read-only; frozen HRL config zero new
  parameters/weight updates; no training/LLM/internet.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked.
- No role field supplied to runtime; expected evaluator fields used only for
  post-run checks; no answer keys in journal.
- Capability implementation remains external harness; HRL planner schedules
  and HRL Frontier selects; no claim of native core hypothesis generation.
- Taxonomy: `capability_result`, `provenance_status`, `promotion=NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-145B\run.py --device cuda --out .\NEXUS-145B\runs\category-v1
```
