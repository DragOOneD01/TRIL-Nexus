# NEXUS-167R5-AUDIT-R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Read-only audit fix; no training/inference agent-run.

## Root cause from AUDIT v1

`AUDIT_PARTIAL` because `expected_symbols_present=False`; only missing item:

```text
{'file': 'NEXUS-167R2/curriculum167.py',
 'missing': ['concept_vector', 'stage_subsets', 'word_type_split']}
```

That file is a runtime wrapper that loads NEXUS-167/curriculum167.py and copies
its symbols in a loop; AST top-level scanner cannot see those reexports. The
functions exist in NEXUS-167/curriculum167.py.

## Fix in fresh R1

- `audit.py` wrapper reads NEXUS-167R5-AUDIT/audit.py read-only, replaces only
  the target tuple with:
  - audit `NEXUS-167/curriculum167.py` for `concept_vector`, `stage_subsets`,
    `word_type_split`;
  - audit `NEXUS-167R2/curriculum167.py` for `selfcheck` only.
- HERE/VERSION switch to NEXUS-167R5-AUDIT-R1; all audit logic, exam design,
  feasibility verdict, integrity anchors and no-execution policy unchanged.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5-AUDIT-R1\audit.py --out .\NEXUS-167R5-AUDIT-R1\runs\audit-r1-v1
```
