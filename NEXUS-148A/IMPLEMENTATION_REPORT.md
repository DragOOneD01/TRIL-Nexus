# NEXUS-148A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Read-only inventory/protocol; no model/network/data.

## Files in `NEXUS-148A`

- `inventory148a.py` — 24 component marker scan, 16 sidecar verification,
  baseline artifacts, competency audit, planned GSM8K/ARC/LARC baselines,
  benchmark identity note.
- `run.py` — writes `inventory.json`, `INVENTORY.md`, `REPORT.md`,
  `summary.json`, `manifest.json`, `results.zip`.
- `PROTOCOL.md` — external evaluation protocol and non-benchmark-targeting
  principle.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-148A\run.py --out .\NEXUS-148A\runs\inventory-v1
```
