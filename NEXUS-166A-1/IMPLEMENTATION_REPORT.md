# NEXUS-166A-1 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

First bounded implementation of 166A design (stages 1-3 + causal probes):
native cognitive language grounding inside existing TRIL loop, without new
transformer/parser/training. Uses frozen 136R4 `direct-frozen` checkpoint
(SHA 32540e...), HRL Composer/Frontier via read-only NEXUS-145B harness,
native VM, and lexical category hypotheses; new authored stimuli only.

## Files

- `probes166a.py`: authored streams/query probes for stages 1-3 and
  contrast/unknown/retracted probes (attribute zora; item dela; actions
  vrin=add, dral=sub; unknown flarg; held-out action+query state transforms).
- `run.py`: wraps 145B `run_hrl_loop_stage`/journal utilities; runs stages,
  checks expectations, evaluates induced queries, performs causal lexical
  ablations (remove dela/vrin/dral; affected fail + unrelated retained ok),
  cold reload child process, native access/retention/checkpoint/core/HRL
  frozen/config/planner gates; writes summary/stages/ablation/cold reload/
  REPORT/results.zip; no raw third-party data; no training/LLM/SVAMP/GSM8K;
  `capability_result=PARTIAL` (bounded domain), `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Formal-inventory 136R4 world and 5 new surfaces only; bounded stages 1-3, not
open-world language understanding or state-transform geometry. Lexical
association/verification harness is Python around frozen model/VM/HRL (as in
145B); causal lesions target lexical entries, not internal neural geometry.
No promotion; human semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-1\run.py --device cuda --out .\NEXUS-166A-1\runs\grounding-v1
```
