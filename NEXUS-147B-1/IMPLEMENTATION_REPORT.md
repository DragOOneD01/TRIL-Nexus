# NEXUS-147B-1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload or evaluation was executed.

## Scope delivered (approved B1)

- `evidence_integrity147b.py` — separate evidence audit layer with
  `VERIFIED/UNVERIFIED/MISSING/INVALID`, hash/source/content-claim/missing &
  circular references/contradiction/withdrawal handling; hash integrity is
  not truth.
- `evidence_planning147b.py` — evidence-need derivation from public native
  issue/state; candidate needs -> frozen HRL Frontier selection via
  `FrontierEvidenceSelector.evaluate`; unique max selects, ties/no reachable
  no selection.
- `probes147b.py` — fresh bounded probes for missing_world_fact,
  ambiguity_resolution (`drem`), unsupported_unknown (`aggregate_total`
  structured probe + `zup` unknown category), contradiction_resolution, and
  integrity fixtures covering all four states.
- `harness147b.py` — probe executions integrating frozen direct model/native
  VM/NEXUS-145B category loop/NEXUS-143 query evaluation, bounded acquisition
  and integrity ledger.
- `run.py` — owner runner with inventory check (147A), checkpoint/integrity,
  native access/retention, HRL calls, cold reload child, taxonomy fields,
  report/summary/archive.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- No training/LLM/internet; historical artifacts/checkpoints read-only.
- No evaluator expected labels in runtime derivation; runtime persisted state
  checked for `expected`/`gold`/`heldout` keys.
- No hardcoded aggregate arithmetic: aggregate probe emits honest UNKNOWN +
  `missing_native_operation`; natural-language grounding/new native op/training
  are B2, separately approved.
- No CellBoundary code/dependency; principle-level inspiration only, MIT
  revision `c5b0a640` noted.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-147B-1\run.py --device cuda --out .\NEXUS-147B-1\runs\planning-v1
```
