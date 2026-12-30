# NEXUS-135 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the 3-implementation x
4-arm objective-grounding runner, probes, documentation and owner command
only.  No evaluation or training was executed by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `probes135.py` | authored grounding probes, worlds, evaluator-only expected objectives and wrong proposals |
| `grounding135.py` | three proposal implementations, four arms, HRL Frontier access calls, evaluation metrics |
| `run.py` | owner entry, native access regressions, retention, integrity, report, archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command and design |

## Reuse inventory

Read-only reuse only:

- frozen NEXUS-132 `model132.py` / `corpus132.py` for L132 proposal;
- NEXUS-090R1/086R1 `core.language` + `quant086.propose` for N090 language
  proposal component;
- NEXUS-090R3/NEXUS-090R1 HRL Frontier access/recovery and native execution
  components via `study091r4.setup`; no old version rolled back;
- NEXUS-090R1 `gates090r1.py` 11 permanent access regressions;
- existing NEXUS-090 native retention procedure.

## Guardrails

- Correct objectives/answers are evaluator-only in A/B/C; arm C injects only
  a wrong proposal; arm D is the independent-objective access reference.
- No deterministic objective router; no parser veto; HRL Frontier remains
  authoritative.
- No training, optimizer updates, checkpoint or historical artifact changes.
- No external LLM; no phrase-to-answer lookup; no mocked Frontier.
- Successful native execution is not semantic certification; human labels
  remain pending; `promotion` remains `NONE`.

## Owner run command

One line, from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-135\run.py --device cuda --out .\NEXUS-135\runs\objective-grounding-v1
```

If `objective-grounding-v1` exists, use a fresh output folder name.
