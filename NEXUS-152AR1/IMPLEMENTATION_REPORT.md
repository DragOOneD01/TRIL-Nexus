# NEXUS-152AR1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network/GSM8K access.

## 152A diagnosis

- All checks passed except `all_expected_symbols_present` (`CATALOG` in
  `nexus021r1.py` was missed because it is a module-level tuple assignment).
- Runtime marker probe confirmed: no HRL/Frontier, quant086 binding, 147B-1
  evidence planning, 090 revision, or external solvers in NEXUS-151
  certification runtime; active-abstention schema and structural verification
  markers recorded separately.
- 151A audit linkage and design docs present; prior audit counts recorded.

## R1 fix

- `inventory152ar1.py`: AST scanner records top-level Assign/AnnAssign names;
  symbol-count/symbol table include assignments; version/output path
  `NEXUS-152AR1`; copied design/protocol/René review docs read-only.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-152AR1\inventory152ar1.py --out .\NEXUS-152AR1\runs\inventory-v1
```
