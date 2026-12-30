# NEXUS-146R2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, cold reload, live session or evaluation was executed.

## Error fixed / new scope

NEXUS-146R1 passed. R2 is a fresh immutable version adding:
1. unseen-surface generalization (`glim` attribute, `tora` item, `nax` action,
   `fep` unknown, `bex` relation) with unseen bounded paraphrases in arms B/C
   and epistemic controls in arm D;
2. `first_contact.py`, a bounded live interactive session for direct owner
   questions after/alongside teaching evidence.

## Files in `NEXUS-146R2`

- `probes146r2.py` — new reference streams, new natural/conversational
  paraphrases, new query probes, new epistemic probes.
- `language146r2.py` — transparent bounded language-to-evidence parser
  extension (owns/holds/keeps, started with, singular items, answer/final
  cues, question canonicalization, pronoun context, live surface detection).
- `run.py` — arms A-D runner reusing NEXUS-146 helpers read-only; R2 streams,
  parser, query checks and report; same gates/taxonomy; fresh output path.
- `first_contact.py` — live interactive prompt using the same frozen model,
  native VM, NEXUS-145B loop and frozen HRL Frontier; session state, commands,
  transcript and live report.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

- Direct-frozen NEXUS-136R4 checkpoint read-only; frozen HRL config zero new
  parameters/weights; no training/LLM/internet; no hardcoded answers.
- Same downstream cognitive mechanism A/B/C; parser is transparent bounded
  interface, fails closed on incomplete/ambiguous/contradiction.
- Historical artifacts/runs read-only; new outputs under `NEXUS-146R2/runs`.
- Taxonomy fields capability_result/provenance_status/promotion; promotion
  remains `NONE`; live session exploratory `capability_result = NOT_RUN`.

## Owner commands

From `F:\Project Wall-E\components\TRIL-Nexus` (one line each, fresh outputs):

Experiment 146R2:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R2\run.py --device cuda --out .\NEXUS-146R2\runs\language-v1
```

Live first contact:

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R2\first_contact.py --device cuda --out .\NEXUS-146R2\runs\first-contact-1
```
