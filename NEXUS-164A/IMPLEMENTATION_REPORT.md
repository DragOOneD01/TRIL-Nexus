# NEXUS-164A implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

164A Cognitive Integration per owner/ChatGPT plan: without new training,
freeze 162A weights and measure whether existing HRL/native competences
(typed_binding, verify_repair, frontier, memory, full 8-contract HRL loop)
can recover interpretation errors before concluding a new semantic model is
needed. Compare arms A-E on same real rows, recovery/regression metrics,
operand justification/ambiguity and HRL planner calls.

## Files

- `model164a.py`: frozen-162A top-k candidate enumerator (op top-k x left/right
  pointer top-k, mapped to slots, 151 slot verification + native stepwise
  execution); `typed_binding`, `verify_repair`, `frontier_select` (tie abstain),
  selfcheck; no weight changes.
- `run.py`: frozen 162A checkpoint/summary SHA check; same salt=NEXUS-158A
  corpus split/exposed-50 exclusion; HRL 8-contract catalog audit and frozen
  HRL Composer graph/paths order resolution; arms A (baseline), B
  (typed_binding), C (+verify_repair), D (full 8-contract loop + memory journal
  + frontier tie abstention), E (structured evidence spec reference); metrics
  accepted correct/wrong/abstain, transitions/recovery/regression vs A, HRL
  stats, candidate stats; historical lineage/core/access/retention gates;
  outputs summary/REPORT/per-split results/memory journal/results.zip; no
  raw question text; no training/GSM8K/LLM/Colab; `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Honest scope

Contract implementations for math (recall/soft_feedback/acquire_program/
typed_binding/verify_repair/frontier/cost_vm/formal_vm) are transparent Python
harness code around frozen 162A, as in 144B; HRL Composer selects contract
order, no full native-autonomy claim. `typed_binding` currently checks
structural/type/slot validity, not full natural-language role semantics;
`frontier` abstains on close candidate tie instead of arbitrary choice. Arm E
receives curriculum evidence graph reference, not runtime input for A-D. No
new training; historical sets remain diagnostics; promotion NONE.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-164A\run.py --device cuda --license-ack --out .\NEXUS-164A\runs\cognitive-integration-v1
```
