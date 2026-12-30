# NEXUS-149E implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference/network executed by coding agent.

## What this version adds

- `verification149e.py` — transparent runtime semantic verifier for
  known-vocabulary cases: program structure coverage, quantity-binding
  multiset (with legitimate fraction whole alias), fraction invariants,
  explicit conflict guard (`X has N item` with conflicting N); selfcheck
  included; never reads gold/evaluator targets and never answers.
- `composition149e.py` — independent general two-owner multiplication+addition
  composition curriculum using only known 149D vocabulary; 4 distinct
  quantities per row; Academy train 120/dev 28/fresh transfer probe 24;
  disjoint from base/paraphrase and probe excluded from train/dev.
- `math_model149e.py` — fail-closed verified runtime wrapping frozen 149D
  route; rejected candidates stored only as `candidate_answer` evaluator
  observability, `answer=None`; active diagnosis from verification failures.
- `run.py` — owner runner: verification/active selfchecks, frozen 149D parent
  hash check, known-vocabulary/unseen-structure gates, conflict-guard clean
  curriculum gate, before transfer/base/paraphrase evaluation, objective
  formulation, Academy continuation via read-only 149D trainer with base/
  paraphrase replay, after transfer/base/paraphrase evaluation, frozen 148B
  GSM8K diagnostic, 7 must-abstain discipline probes, historical core/sidecar/
  access/retention gates, report/archive, training curve CSV+SVG.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Guardrails

No GSM8K training/fitting; no benchmark-specific answer rules/lookup/hidden
solver; official GSM8K test untouched; no external LLM; historical artifacts
read-only; new isolated checkpoint; `promotion = NONE`; honest reporting of
false accepts, wrong answers, retention and limitations (transparent verifier
is bounded and may reject latent correct candidates / cannot detect every
semantic error with covered structure and matching quantities).

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-149E\run.py --device cuda --out .\NEXUS-149E\runs\known-vocab-v1
```
