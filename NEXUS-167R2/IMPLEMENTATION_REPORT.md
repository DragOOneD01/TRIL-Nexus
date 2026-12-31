# NEXUS-167R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Root cause from NEXUS-167R1 run

Startup selfcheck failed before any training:

```text
RuntimeError: selfcheck failed: {'checks': {'model167': False,
'curriculum167': False, 'ref164b_evidence': True,
'ref164b_extractor': True, 'ref164b_synthesis': True}, 'all_ok': False}
```

The curriculum selfcheck called `concept_metrics` with an all-ones predicted
probability vector against the partial multi-label gold vector of a single
example, so predicted set ≠ actual set and `metrics_exact` was false. Since
`model167.selfcheck()` also calls `curriculum.selfcheck()`, both booleans were
false. No stage training had started.

## Fix in fresh R2

- `curriculum167.py`: loads NEXUS-167/curriculum167.py read-only under a
  private module name, reexports all logic/constants, and replaces only
  `selfcheck()` with a matching gold/probability fixture (so exact_set=1,
  micro/macro F1=1).
- `run.py`: compiles NEXUS-167/run.py source read-only in memory with the
  prior `curriculum153cr3 → curriculum` correction plus allowing
  `curriculum167` wrapper in NEXUS-167R2; sets HERE/VERSION to NEXUS-167R2.
- No earlier file edited; stage/Academy/control/comparison logic unchanged.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R2\run.py --device cuda --license-ack --out .\NEXUS-167R2\runs\staged-real-r2-v1
```
