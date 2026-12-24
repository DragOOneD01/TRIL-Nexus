# NEXUS-094R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent did not execute the self-probe or
any functional Python command. The owner runs the command in `README.md`.

## Scope

NEXUS-094R2 is a diagnostic-only revision. It performs no training and changes
no weights. It reuses by import:

- frozen 090R3 cognition/Frontier and 087 dialogue/010 memory;
- `cognition094.Contact094` for grounding, evidence verification, scoped facts
  and native inventory diagnostics;
- `language094.Translator094` only for response realization;
- the selected 094/094R1 checkpoint read-only, with SHA sidecar/selection
  verification, or the frozen 093 parent when no `--fit-dir` is supplied.

## Files

| File | Responsibility |
|---|---|
| `selfprobe094r2.py` | Model loader, formal frame sessions, probe oracle, event summary and report |
| `run.py` | Owner entry point, historical 093/094/094R1 source pins, manifest, diagnostics and report |

## Acceptance

- The run is complete only if historical pins verify, the selected checkpoint
  (if any) verifies against its receipt, all probes are recorded, and historical
  files are unchanged after the run.
- Report grounding, native execution and realization separately; do not turn a
  diagnostic result into PASS or promotion.
- If a probe fails grounding, report the exact formal frame and returned frames;
  if grounding passes but realization fails, report the realized text and
  roundtrip separately.
