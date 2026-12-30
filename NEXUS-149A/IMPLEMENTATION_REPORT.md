# NEXUS-149A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Read-only inventory/design; no inference/training/
network/benchmark data.

## Files in `NEXUS-149A`

- `inventory149a.py` — component/marker scan including parent checkpoint,
  16 sidecar verification, baseline reports, 148B summary, Phase B targets,
  non-negotiable no-benchmark-fitting principle.
- `run.py` — writes inventory/report/summary/manifest/archive.
- `DESIGN.md` — parent lineage correction (NEXUS-136R4, not 090R4), Phase B
  competency directions and proposed NEXUS-149B increment.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No fitting to GSM8K/test/diagnostic; no benchmark-specific solver/parser;
no external LLM; no training in 149A; historical artifacts read-only;
promotion NONE; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149A\run.py --out .\NEXUS-149A\runs\inventory-v1
```
