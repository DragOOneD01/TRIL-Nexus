# NEXUS-144B implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload or evaluation was executed.

## Files in `NEXUS-144B`

- `probes144b.py` — evidence streams `vora` (attribute), `shen` (item),
  evidence query probes, memory seed definitions and memory probes.
- `harness144b.py` — retrieval from public observation worlds, native candidate
  verification, HRL Frontier selection/reconciliation, HRL contract-planned
  loop, binding-memory acquisition/journal, memory-probe evaluation.
- `inventory144b.py` — Step A wrapper over NEXUS-144A inventory.
- `run.py` — full bounded loop + cold reload + query/memory checks + integrity
  gates.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- Direct-frozen NEXUS-136R4 checkpoint read-only; frozen HRL config zero new
  parameters/weight updates; no training/LLM/internet.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked.
- Candidate retrieval from observation worlds; memory aliases from explicit
  definitions; expected objectives/answers evaluator-only and absent from
  journals.
- Capability implementation remains external harness; HRL planner schedules
  and HRL Frontier selects; no claim of native core hypothesis generation.
- `promotion` remains `NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-144B\run.py --device cuda --out .\NEXUS-144B\runs\loop-v1
```
