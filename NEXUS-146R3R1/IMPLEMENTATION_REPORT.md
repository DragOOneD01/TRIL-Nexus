# NEXUS-146R3R1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** Coding agent prepared source/docs only; no training,
inference, interactive session or evaluation was executed.

## Error fixed

NEXUS-146R3 failed at `r4.verify()` with:

```text
ValueError: Seal mismatch at F:\Project Wall-E\components\TRIL-Nexus\AGENTS.md
```

Cause: NEXUS-090R4 historical manifest pins repository-root `AGENTS.md`, which
was updated legitimately after the 090R4 release. R3R1 replaces the
abort-on-first `r4.verify()` call with `_verify_historical_manifests()`:
- verifies every entry of the NEXUS-090R4/R3/R2/R1 manifest chain + checkpoint;
- any runtime-critical (non-doc) mismatch fails closed;
- `.md` documentation mismatches are recorded explicitly as
  `documentation_drift` and do not block the executable runtime;
- report keeps `provenance_status` and `runtime_provenance_status` separate.

## Files in `NEXUS-146R3R1`

- `first_contact.py` — fixed live wrapper over read-only NEXUS-090R4 setup +
  Dialogue090R4, commands `/help`, `/examples`, `/state`, `/about`, `/quit`,
  transcript/summary/live report; manifest/checkpoint/core checks.
- `AGENTS.md`, `README.md`, `DESIGN.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails unchanged

No training, no external LLM, no internet, no hardcoded answer lookup;
historical artifacts read-only; honest limits kept visible (no learned
identity/self-model; no cross-item aggregate total; unsupported input stays
UNRESOLVED); `promotion = NONE`.

## Owner command

From `F:\Project Wall-E\components\TRIL-Nexus` (one line, fresh output):

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-146R3R1\first_contact.py --device cuda --out .\NEXUS-146R3R1\runs\first-contact-1
```

If the folder exists, use `first-contact-2`.
