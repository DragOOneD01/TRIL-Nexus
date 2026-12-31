# NEXUS-161A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Phase 1 of NEXUS-160A integration plan: read-only feasibility audit and
concept/pointer interface for adapting the recovered 136R4 Factor136-style
architecture (TransformerEncoder + ConceptMemory + pointer queries + HRLAdapter;
no decoder) to math word problems on approved real teacher language.

## Files

- `audit161a.py`: builds approved real corpus with exposed-50 exclusion; uses
  salt=NEXUS-158A split; identifies single binary-op rows; maps each operand
  slot to a unique token span via `quantities151.extract_quantity_details`;
  records per-split counts/operation distributions/pointer-ready rate/token
  length stats/pointer failure reasons; defines concept schema/runtime contract;
  checks splits/license/pointer feasibility; writes counts/schema only (no raw
  text), `summary.json`, `curriculum-manifest.json`, `REPORT.md`, `results.zip`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Scope / limits

No training, no inference, no SVAMP/GSM8K metric, no external LLM, no
historical modification. Single-op scope is add/sub/mul/div with two distinct
quantity slots; nested/multi-step/frac_of remain Phase 2/3. 136R4 100% was on
small formal inventory; real-math transfer unproven. `promotion = NONE`.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-161A\audit161a.py --license-ack --out .\NEXUS-161A\runs\concept-audit-v1
```
