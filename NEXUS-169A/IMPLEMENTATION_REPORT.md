# NEXUS-169A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Implement R169-A: harder synthetic independent exam over the frozen R12R1
native discovery runtime, following `NEXUS-169-AUDIT` design and owner
approval to start with arm A. Real-language matched Transformer arm B is not
part of this version. Protocol gates are kept separate from capability
mastery; honest category failures are expected and reported.

## Files (all new; no earlier file edited)

- `exams169a.py`: 64-item fresh harder suite in six categories (H1 heldout
  combinations 12; H2 multi-event 8; H3 ambiguity/context 12; H4
  counterfactual update/restore 8; H5 unknown acquisition/new construction
  12; H6 false-accept guards 12), public teaching/queries and sealed gold
  separate; per-category grader with correct/abstention/false-accept/accuracy;
  category and overall floors; selfcheck.
- `controls169a.py`: hand-coded schema baseline (H1), selection-only fixed-list
  baseline (H1), random/shuffled states, language-only, causal role ablations,
  no-observation ablation on H5; selfcheck.
- `run.py`: verifies frozen chain via reused R12 entry helpers read-only plus
  R12R1/audit169 hashes; runs base discovery with frozen HRL Frontier; executes
  harder exam protocol in staged states; saves journal; cold reload child
  without gold; controls; scaling metrics; retention L/W/P/C/S/R10/R11
  Tier-1/2/3/4 + R12R1; historical lineage/core/checkpoints/access/retention;
  summary/REPORT/manifest/results.zip. Protocol gates separate from capability
  mastery; no training/network/external LLM/adapter/solver/raw text;
  `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Expected honest reading

- H1 within learned frames should remain strong (held-out combinations).
- H2 multi-event, H3 conflict/context, H4 same-surface remapping, H5 new
  length-7 construction, H6 invalid-slot false accepts and distractors are
  intentionally outside the current runtime's validated abilities; they
  should expose a non-saturated spread instead of the R12 ceiling.
- Category mastery is capability evidence; protocol gates only assert
  integrity/retention/controls/cold reload/no fabricated success.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-169A\run.py --out .\NEXUS-169A\runs\r169a-hard-native-v1
```
