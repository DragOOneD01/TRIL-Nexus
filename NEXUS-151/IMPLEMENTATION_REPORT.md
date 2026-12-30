# NEXUS-151 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## What this version adds

- `quantities151.py` — transparent quantity extraction (digit/decimal tokens,
  number words zero..twenty, comma normalization), slot-program q0..q11 token
  encode/parse, structure signatures/coverage, binding, literal-to-slot
  conversion with fraction whole alias, selfcheck.
- `nlsynth151.py` — broad independent natural-language synthetic math
  curriculum (11 families, varied surface wording/owners/items, large values,
  optional irrelevant-number distractors); 1200 train / 140 dev / 120 fresh
  probe; disjoint from all prior curricula; no GSM8K data.
- `slot_runtime151.py` — slot verification (structure, slot range, >=2
  distinct slots, fraction invariants), stepwise exact execution with trace,
  rollback, native arithmetic cross-check, ranked beam candidate recovery,
  active failure diagnosis, selfcheck.
- `slotmodel151.py` — new isolated char-encoder / slot-program-decoder model
  trained from scratch on converted prior independent curricula + nlsynth;
  beam runtime with verification/planner/recovery and calibrated confidence
  threshold; per-case observability including extracted/used/unused quantities
  and planner trace/attempts/rollbacks.
- `run.py` — owner runner: selfchecks, frozen lineage checkpoint hash checks,
  deterministic curriculum rebuild + slot conversion consistency checks,
  clean verification/conflict checks, training + curve, dev-only calibration,
  nlsynth transfer + converted retention (base/paraphrase/composition/lexical/
  chain), frozen 148B GSM8K diagnostic with preregistered target correct>=1
  and wrong=0, discipline probes, historical integrity/access/native
  retention gates, report/archive.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no benchmark-specific rules/parser/lookup/hidden
solver; official GSM8K test untouched; no external LLM; historical artifacts
read-only; new isolated checkpoint; `promotion = NONE`; honest reporting of
GSM8K correct/wrong/abstentions and limits (slot verification bounded,
synthetic independent curriculum, unsupported constructs like percentages or
multi-word number compounds).

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-151\run.py --device cuda --out .\NEXUS-151\runs\slot-v1
```
