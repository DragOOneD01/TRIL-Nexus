# NEXUS-153C implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding
agent.

## Files

- `real_curriculum153c.py` — real-language placeholder rendering, placeholder-
  to-slot mapping (including number-word counting), prefix equation to slot
  program parser, exact execution/answer validation, constant-literal/error
  filtering, dedup, deterministic hash train/dev/sealed split, selfcheck.
- `run.py` — owner runner: license acknowledgement gate; corpus/license hashes;
  exposed-50 normalized hash exclusion; split manifest; new isolated char→slot
  model training via read-only NEXUS-151 trainer with dev early stop/curve;
  dev-only confidence calibration; one-pass sealed real split evaluation;
  exposed-50 diagnostic regression; SVAMP observed regression; per-case results
  without raw third-party question text; historical integrity/access/native
  retention gates; report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails / limits

No SVAMP challenge training; no GSM8K training/test access; official GSM8K
test sealed; exposed 50 excluded from training and used only regression; no
external LLM/hidden solver; owner must acknowledge upstream ASDiv/MAWPS license
terms; no raw third-party question text committed; `promotion = NONE`.
Sealed split is a new held-out split from the approved real corpus, not an
external benchmark; SVAMP regression is observed (153B baseline 5/1000).

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-153C\run.py --device cuda --license-ack --out .\NEXUS-153C\runs\real-train-v1
```
