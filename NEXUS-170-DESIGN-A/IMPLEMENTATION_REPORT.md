# NEXUS-170-DESIGN-A implementation report

## Status

**DESIGN ONLY — NOT IMPLEMENTED.** No training/inference/network/new runtime
executed by coding agent.

## Purpose

Prepare learner-side technical design specification for the jointly reviewed
TRIL Educational Interface contract from NEXUS-170-AUDIT, NEXUS-170-AUDIT-R1R2,
frozen R169-A/B baselines and evaluator refinements. Stop after design; no
implementation authorized until joint review and explicit owner approval.

## Files (all new)

- `REPORT.md`, `NATIVE_OPERATION_MAPPING.md`,
  `native_operation_mapping.json`.
- `schemas/request_envelope.schema.json`,
  `schemas/response_envelope.schema.json`,
  `schemas/payloads.schema.json`.
- `LEARNER_STATE_CONTRACT.md`, `EXAMINATION_ISOLATION_CONTRACT.md`,
  `EVIDENCE_BOUNDARIES.md`, `OPEN_INTERFACE_QUESTIONS.md`,
  `IMPLEMENTATION_GAP_INVENTORY.md`, `REMEDIATION_NEXUS_156A.md`.
- `AGENTS.md`, `README.md`, `validate_design.py`.

## Key decisions

- Existing L/W/P/C/S teach/save/reload callables and R12 discovery are
  AVAILABLE at component level; reset/feedback/query/inspect are PARTIAL;
  raw-English query is UNSUPPORTED; no callable invented.
- Request/response envelopes separate protocol execution status from cognitive
  outcome; explicit answer/abstain/unsupported/unknown outcomes; state hashes
  before/after; consumed evidence refs; resource consumption.
- Tutor supplies only public explicit teaching, world observations, corrective
  feedback, raw-English exam queries or legitimate exam context; no hidden
  hypotheses/repairs/gold; supervised vs situated tracks distinct.
- Examination read-only by default; independent evaluator owns gold/scoring;
  inspect diagnostic-only; no persistent learning during exam unless declared;
  HRL/evidence access preserved.
- Learner state: per-learner journal isolation proposed; existing conflict
  keeps old commitment and no multi-learner/merge API documented as gaps.
- Arms A/B/C/no-teaching/ablation/paired-seed/matched-budget/retention support
  is designed order-neutral; no curriculum-specific implementation.
- Historical NEXUS-156A defect recorded; prohibited as functional dependency;
  future implementation must create fresh corrected file in its own version.

## Limits

- Design only; schema conformance and integrated functionality are NOT claimed
  before implementation/execution. `validate_design.py` only validates
  documents/audit inputs/references read-only.

## Owner validation command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-170-DESIGN-A\validate_design.py --out .\NEXUS-170-DESIGN-A\runs\design-validation-v1
```
