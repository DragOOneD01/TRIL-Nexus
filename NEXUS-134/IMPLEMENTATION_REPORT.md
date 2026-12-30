# NEXUS-134 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the handoff probes, real
native integration, documentation and owner command only.  No evaluation or
training was executed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `probes134.py` | authored handoff probes, worlds and independent native objectives |
| `handoff134.py` | frozen NEXUS-132 loading, advisory trace, narrow bridge, real native handoff evaluation |
| `run.py` | owner entry, native access regressions, retention, integrity, report, archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse inventory

Read-only reuse:

- NEXUS-132 `model132.py` and `corpus132.py` for frozen contract-v3 parser and
  summary/semantic helpers;
- NEXUS-090R3 real runtime and NEXUS-090R1 access/recovery core via
  `study091r4.setup` for native execution;
- NEXUS-090R1 `gates090r1.py` permanent access regressions (11 real gates);
- NEXUS-090 existing native retention procedure;
- NEXUS-090R3/NEXUS-090R1 real `request_access`, `snapshot`, `try_native`,
  `explore`/`run_plan` paths; no mocked Frontier.

Frozen language checkpoint:
`NEXUS-132/runs/contract-v3-v1/reverse-step-0512.pt` with sidecar SHA-256.

## Guardrails

- No training, optimizer updates, checkpoint or historical artifact changes.
- No external LLM; no phrase-to-answer lookup; no hidden semantic solver.
- Frozen NEXUS-132 parser is advisory only and never supplies independent
  evidence or authorizes state.
- Narrow bridge only for positive ownership ask_count with bound owner/item;
  other fine relations are not silently collapsed.
- Raw utterance, provenance and independent objective preserved for Frontier.
- Native access gates and retention run in addition to handoff probes.
- Successful native execution is not semantic certification; human labels
  remain pending; `promotion` remains `NONE`.

## Owner run command

One line, from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-134\run.py --device cuda --out .\NEXUS-134\runs\frontier-handoff-v1
```

If `frontier-handoff-v1` exists, use a fresh output folder name.
