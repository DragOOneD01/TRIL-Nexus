# NEXUS-146 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload or evaluation was executed.

## Files in `NEXUS-146`

- `probes146.py` — natural/conversational presentations generated from
  NEXUS-145B-R1 reference streams + arm D epistemic probes.
- `language146.py` — bounded transparent language-to-evidence parser
  (inventory/action/query/final/answer, number words, pronouns, fail-closed
  incomplete/ambiguous/contradiction).
- `inventory146.py` — Step A wrapper over NEXUS-145A inventory.
- `run.py` — arms A/B/C/D execution, extraction equivalence checks, same
  NEXUS-145B cognitive loop, query checks, cold reload, integrity/native gates,
  taxonomy fields.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- Direct-frozen NEXUS-136R4 checkpoint read-only; frozen HRL config zero new
  parameters/weights; no training/LLM/internet.
- Same downstream mechanism A/B/C; only evidence presentation/extraction
  differs; parser is transparent interface schema, no answer lookup.
- Arm D incomplete/ambiguous/contradictory/unsupported evidence fails closed.
- All 16 checkpoint sidecars, `core.unchanged()`, NEXUS-090R1 access (11) and
  native retention checked.
- Taxonomy fields capability_result/provenance_status/promotion; `promotion`
  remains `NONE`; human semantic audit pending.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146\run.py --device cuda --out .\NEXUS-146\runs\language-v1
```
