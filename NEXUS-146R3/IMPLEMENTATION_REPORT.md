# NEXUS-146R3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, interactive session or evaluation was executed.

## Root cause addressed

NEXUS-146R2 `first_contact.py` was too narrow: it used only the
NEXUS-136R4 direct-frozen concept model and a custom template parser
(`<owner> has <number> <color> <item>` with six corpus items/four colors), so
first-person `"I have ..."`, arbitrary item nouns (`pinguins`) and general
speech were rejected, and the already validated historical NEXUS-090R4
open-vocabulary dialogue stack was not reused.

## Files in `NEXUS-146R3`

- `first_contact.py` — versioned live wrapper over read-only NEXUS-090R4
  `verify`/`setup` and `dialogue090r4.Dialogue`; commands `/help`, `/examples`,
  `/state`, `/about`, `/quit`; writes `transcript.jsonl`, `summary.json`,
  `LIVE_REPORT.md`; checks manifest/checkpoint/core integrity at start/end.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Honest limits documented in code and report

- No learned identity/self-model; identity/social questions are not answered
  as if cognition existed; `/about` is transparent harness metadata only.
- Cross-item aggregate "items in total" is unsupported by the validated core;
  per-item counts and same-item attribute sums are the supported route.
- Out-of-grammar input remains `UNRESOLVED` with explanation; no hardcoded
  answer lookup, no hidden arithmetic solver, no external LLM/internet.
- No training; frozen historical weights; taxonomy fields:
  `capability_result=NOT_RUN` (exploratory live session), provenance
  `VERIFIED` if manifest/checkpoint/core integrity pass, `promotion=NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R3\first_contact.py --device cuda --out .\NEXUS-146R3\runs\first-contact-1
```

If the folder exists, use `first-contact-2`.
