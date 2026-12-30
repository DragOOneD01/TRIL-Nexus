# NEXUS-133 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** The coding agent prepared the transfer probe suite,
frozen-checkpoint evaluator, human-audit sheet, Frontier-next design and owner
command only.  No evaluation, training or checkpoint execution was performed
by the coding agent.

## Files

| File | Responsibility |
|---|---|
| `probes133.py` | fresh transfer probes and evaluation-only unseen-verb rubric |
| `transfer133.py` | frozen NEXUS-132 checkpoint loading, parser variants, realization evaluation, human CSV |
| `run.py` | owner entry, integrity checks, report, archive |
| `AGENTS.md`, `README.md`, `DESIGN.md` | scope, command, design |
| `HUMAN_AUDIT.md` | independent human audit rubric |
| `HRL_NEXT.md` | proposed NEXUS-134 HRL Frontier handoff protocol |

## Reuse

Read-only reuse only:

- NEXUS-132 `corpus132.py` and `model132.py` for contract-v3 schema, masks,
  `Factor132`, beam realization and summary helpers;
- NEXUS-110 `model110.py` for roles/encoding conventions;
- NEXUS-093 `language093.py` for masked pointer decoding.

NEXUS-132 checkpoints are loaded read-only with sidecar integrity checks:
`parse-step-0512.pt` as anchor and `reverse-step-0512.pt` as active.

## Guardrails

- No training, optimizer updates or checkpoint modification.
- No old implementation or run edited.
- No external LLM; no phrase-to-answer lookup.
- Gold frames scoring-only; unseen-verb mapping is evaluation-only and never
  enters inference.
- Loss/gradient not used as competence evidence.
- Ambiguity and multi-relation probes reported out-of-contract; no abstention
  capability is fabricated.
- HRL Frontier not called in NEXUS-133; deferred to NEXUS-134 with a separate
  handoff protocol in `HRL_NEXT.md`.
- `promotion` remains `NONE`; human labels remain pending.

## Owner run command

One line, from `F:\Project Wall-E\components\TRIL-Nexus`:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-133\run.py --device cuda --beam 16 --out .\NEXUS-133\runs\transfer-v1
```

If `transfer-v1` exists, use a fresh output folder name.
