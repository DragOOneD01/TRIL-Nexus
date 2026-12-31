# NEXUS-160AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Bugs fixed in audit script

1. `all_expected_symbols_present=False` in 160A because `_scan` recorded only
   functions/classes, treating top-level `CATALOG` assignment in
   `nexus021r1.py` as missing. R1 records top-level Assign/AnnAssign targets in
   `constants` and includes them in the symbol check.
2. `seq2seq_successors_detected=False` because architecture flags used
   `scans.get(...)` populated only by TARGETS, not successors. R1 stores
   encoder/decoder/ConceptMemory/HRLAdapter booleans on each successor scan
   and reports them directly.

No substantive repository finding changed; failed 160A output preserved
untouched. Version/folder/provenance updated to NEXUS-160AR1. Read-only static
audit only; no training/inference/GSM8K/external LLM; `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-160AR1\audit160a.py --out .\NEXUS-160AR1\runs\arch-audit-v1
```
