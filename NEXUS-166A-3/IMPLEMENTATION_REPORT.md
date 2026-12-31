# NEXUS-166A-3 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Third bounded Native Cognitive Language Grounding step: controlled
generalization, chain explanations/conflicts, template and temporal contrasts,
controlled no-journal/prior-journal baselines, full lexical ablations and
internal prototype lesion probes. Reuses frozen 136R4 `direct-frozen`
(SHA 32540e...), 145B category/HRL loop, 140/144B explanation binding, frozen
HRL planner/Frontier and native VM. No new transformer/parser, no training,
no external LLM, no third-party data.

## Files

- `probes166a3.py`: imports 166A-2 streams and base explanations read-only;
  adds five transitive/chain definitions (`sola`, `virel`, `fela`, `tavi`,
  `ruvo`), three conflict definitions; authored query/action probes covering
  all 4 query templates, temporal current/initial contrasts, action templates
  via synonym-expanded surfaces, action-then-initial contrasts, two/three-
  action sequences, multi-owner/attribute/item counterfactuals, conflict
  retention and fail-closed negatives (`zora`, `quen`, `flarg`).
- `run.py`:
  - runs 166A-2 acquisition streams with frozen model/HRL/VM and journal;
  - acquires base + chain explanations via `binding140.acquire_binding`;
    verifies conflicts fail closed without journal mutation;
  - unified surface expansion for category entries + explanation bindings,
    owner copy-pointer allowance for novel owners, fail-closed on ungrounded
    non-owner tokens;
  - action evaluator supports arbitrary action sequences by native stepwise
    execution and state replacement; temporal initial query after action uses
    native initial-state semantics;
  - evaluates main suite, no-journal baseline, prior-166A-2-journal boundary,
    all-association ablations and prototype lesions;
  - cold reload child; checkpoint/core/imported-asset integrity; native
    access/retention; HRL frozen/config/call counts; journal answer-key check;
    writes `summary.json`, `REPORT.md`, per-phase JSON and `results.zip`;
  - `capability_result=PARTIAL` (bounded domain), protocol gates separate
    from capability, `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Bounded formal-inventory 136R4 world and newly authored probes; not
SVAMP/GSM8K/open-world language. No direct rerun/comparison with 164B
real-corpus extractor or 165A (different domain/optional unrun baseline);
166A-3 is internal mechanism generalization and baseline separation. Lexical/
explanation memory and evaluator are transparent Python harness around frozen
model/VM/HRL. Prototype geometry/lesions are in-memory and do not prove shared
geometric structure; lesion selectivity is reported. No promotion; human
semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-3\run.py --device cuda --out .\NEXUS-166A-3\runs\grounding-generalization-v1
```
