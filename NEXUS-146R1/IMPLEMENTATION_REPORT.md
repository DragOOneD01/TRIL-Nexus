# NEXUS-146R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Fix prepared; coding agent executed nothing.

## Error fixed

`NEXUS-146/probes146.py` natural/conversational presentation generator raised
`StopIteration` for the relation control utterance (`the boxes are beside the
cups`) because the action branch assumed a digit quantity. R1 fixed condition:
action branch requires surface token AND a digit token; otherwise generic
inventory+utterance+answer presentation is used.

## Files

- `NEXUS-146R1/probes146.py` — fixed presentation generation; epistemology
  probes unchanged.
- `NEXUS-146R1/run.py` — shim reusing NEXUS-146 run/language/inventory modules
  read-only with `VERSION='NEXUS-146R1'`.
- `NEXUS-146R1/AGENTS.md`, `README.md`, `DESIGN.md`,
  `IMPLEMENTATION_REPORT.md`.

## Guardrails unchanged

Arms A–D protocol; same downstream cognitive mechanism; transparent bounded
parser; no external LLM/training/internet; historical checkpoints/core
read-only; taxonomy fields; `promotion = NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R1\run.py --device cuda --out .\NEXUS-146R1\runs\language-v1
```
