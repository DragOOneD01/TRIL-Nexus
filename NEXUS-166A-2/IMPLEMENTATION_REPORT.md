# NEXUS-166A-2 implementation report

## Status

**IMPLEMENTED_NOT_RUN.** No training/inference executed by coding agent.

## Purpose

Second bounded Native Cognitive Language Grounding step (166A design stages
4-6 + causal probes and prototype geometry/lesions). Reuses existing frozen
136R4 `direct-frozen` checkpoint (SHA 32540e...), NEXUS-145B category/HRL loop
and journal utilities, NEXUS-140/144B explanation binding, frozen HRL
contract planner/Frontier, and native VM. No new transformer/parser, no
training, no external LLM, no third-party data.

## Files

- `probes166a2.py`: imports authored 166A-1 streams/queries read-only; adds
  retained-attribute `luma`; stage 4 composition probes (attr+item, action+
  attr+item, two sequential actions); stage 5 novel owner/quantity probes and
  unknown `flarg` no-commit probe; stage 6 explanation episodes (`kora=red`,
  `bela=cups`, `nira=gets`) and held-out/composed probes.
- `run.py`:
  - wraps `harness145b.run_hrl_loop_stage` / category journal;
  - expands acquired attribute/item/action surfaces before frozen-model parse
    and native VM evaluation; fails closed on ungrounded non-owner surfaces;
    novel owner names (e.g. `nora`) are allowed because the model reads owners
    via its copy pointer (same as 166A-1 `john`/`nora` probes);
  - sequential action composition executes first action natively, feeds the
    resulting quantity as the next initial state, then executes the second
    action and query natively;
  - explanation acquisition via `harness144b.acquire_memory_bindings` /
    `binding140`; explanation probe evaluation fails closed (`no_commitment`)
    when a required alias is absent, preventing parser collapse to an
    accidental answer;
  - category and explanation lexical ablations (affected fail, unrelated
    retained correct);
  - internal `ConceptMemory.prototypes` geometry measurement using correct
    singular concept IDs (`obj:apple`, `obj:pear`, `obj:box`, `obj:bag`,
    `obj:pen`, `obj:cup`; `act:*`; `attr:*`), plus in-memory deep-copied
    prototype zero-lesions (`act:add`, `act:sub`, `obj:cup`) with affected/
    retained reporting; historical checkpoint untouched;
  - cold reload child process; integrity/native access/retention/HRL
    frozen/journal checks; writes `summary.json`, `REPORT.md`, per-stage/
    composition/explanation/ablation/geometry/lesion JSON and `results.zip`;
  - `capability_result=PARTIAL` (bounded domain), protocol gates separate
    from capability, `promotion=NONE`.
- `AGENTS.md`, `README.md`, `IMPLEMENTATION_REPORT.md`.

## Limits

Formal-inventory 136R4 world, 5 new surfaces from 166A-1 plus explanation
surfaces, bounded authored probes; not SVAMP/GSM8K/open-world language.
Capability evaluator and lexical/explanation association memory are
transparent Python harness around frozen model/VM/HRL. Prototype cosine
geometry is measured but does not prove shared geometric structure;
prototype lesions are in-memory deep copies and only test selective
behavioral sensitivity, not neural reinterpretation. Explanation acquisition
uses explicit `<surface> means <target>` interface. No promotion; human
semantic audit pending.

## Owner command

```powershell
.\.venv-neural\Scripts\python.exe -u -B .\NEXUS-166A-2\run.py --device cuda --out .\NEXUS-166A-2\runs\grounding-stage46-v1
```
