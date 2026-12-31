# NEXUS-167R5 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Owner-approved Stage-L-only design after NEXUS-167R5-AUDIT-R1:
- no external alias adapter; explicit LetterConceptSpace inside new version;
- independent orthographic exams L1-L4 with approved floors 0.95/0.90/0.90/0.90;
- masked-character benchmark and threshold 0.40 preserved as historical
  reference only (not rerun, not sole mastery proof);
- transparent orthographic test oracle separated from runtime inference and
  from native VM semantic authority; no fake semantic authority.

## Files

- `letter_runtime.py`: `LetterConceptSpace` (26 orthogonal prototypes,
  form→concept journal, conflict/unknown fail-closed, save/load),
  `PositionBinder`, `OrderComposer`, `OrthographicMemory` (teach/recall,
  evidence-sufficient reconstruct, verify/repair with no-commitment on
  ambiguity/insufficient evidence), `LetterRuntime` dispatcher over public
  tasks, selfcheck.
- `exams167r5.py`: curriculum forms (52 lowercase/uppercase), independent L1-L4
  public inputs + separate sealed gold, metrics (`identity_accuracy`,
  `discrimination_accuracy`, `binding_exact`, `order_exact`, `compose_exact`,
  `order_discrimination_accuracy`, `memory_recall_exact`,
  `reconstruction_exact`, `verify_exact`, `repair_exact`,
  `abstention_on_insufficient_evidence`, `false_accept_rate`), approved-floor
  mastery evaluation, selfcheck.
- `run.py`: license-gated real train word types; builds suite; acquires 52
  form associations + conflict probe; teaches memory records; saves journals;
  hot runtime predictions; grader metrics; cold reload child without gold;
  historical masked reference; lineage/core/checkpoint/access/retention gates;
  writes summary/REPORT/exam JSON/results.zip; no W/P/C; no raw question text;
  promotion NONE.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Controlled explicit symbolic letter-concept space and exact orthographic
operations; not a learned visual glyph recognizer or general language model.
Real held-out word letter sequences are used for L2/L3, taught real train word
types for L4; all converted to concept IDs/letter forms, no raw questions
stored. `capability_result=PARTIAL` (if mastered) or `FAIL`; never promotion;
human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-167R5\run.py --license-ack --out .\NEXUS-167R5\runs\orthographic-exams-v1
```
